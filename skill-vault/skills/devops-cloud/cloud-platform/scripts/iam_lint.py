#!/usr/bin/env python3
"""Least-privilege lint for cloud IAM documents. Standard library only, offline.

Auto-detects each input JSON file:
  * AWS IAM policy document ({"Statement": [...]}, also wrapped as returned by
    `aws iam get-policy-version` or `aws s3api get-bucket-policy`); identity,
    resource and role trust policies.
  * GCP IAM policy ({"bindings": [...]}) as returned by `gcloud ... get-iam-policy --format=json`.
  * Azure role assignments (list with roleDefinitionName and scope) as returned by
    `az role assignment list --all`, and Azure custom role definitions.

Findings carry severity high, medium or low with a fix hint. This is a fast,
local first pass; also run the provider's own policy analyzer before applying.

Examples
  python3 iam_lint.py policies/*.json
  python3 iam_lint.py --fail-on medium --json role-policy.json
  python3 iam_lint.py --self-test

Exit code: 0 no finding at or above --fail-on (default high), 1 otherwise, 2 input error.
"""
import argparse
import json
import sys
from pathlib import Path

SEV = {"low": 1, "medium": 2, "high": 3}
READ_VERBS = ("Get", "List", "Describe", "Head", "BatchGet", "Query", "Scan", "Search", "Lookup", "View", "Check")
ESCALATION = {
    "iam:passrole", "iam:createpolicyversion", "iam:setdefaultpolicyversion", "iam:attachuserpolicy",
    "iam:attachrolepolicy", "iam:attachgrouppolicy", "iam:putuserpolicy", "iam:putrolepolicy",
    "iam:putgrouppolicy", "iam:createaccesskey", "iam:createloginprofile", "iam:updateloginprofile",
    "iam:updateassumerolepolicy", "iam:addusertogroup", "iam:createuser", "iam:createrole",
    "sts:assumerole", "lambda:updatefunctioncode", "lambda:createfunction", "ec2:runinstances",
    "cloudformation:createstack", "glue:updatedevendpoint", "ssm:sendcommand", "ssm:startsession",
}
SENSITIVE_SERVICES = {"iam", "sts", "organizations", "kms", "secretsmanager", "account", "sso"}
GCP_BASIC = {"roles/owner": "high", "roles/editor": "high", "roles/viewer": "low"}
GCP_ESCALATION = {
    "roles/iam.serviceaccounttokencreator", "roles/iam.serviceaccountuser", "roles/iam.serviceaccountkeyadmin",
    "roles/resourcemanager.projectiamadmin", "roles/iam.securityadmin", "roles/iam.roleadmin",
    "roles/iam.workloadidentitypooladmin", "roles/resourcemanager.organizationadmin",
}
AZ_PRIVILEGED = {"owner", "contributor", "user access administrator", "role based access control administrator"}


def as_list(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


class Findings:
    def __init__(self):
        self.items = []

    def add(self, sev, file, where, msg, fix):
        self.items.append({"severity": sev, "file": file, "where": where, "message": msg, "fix": fix})


# ---------------------------------------------------------------------------
# AWS
# ---------------------------------------------------------------------------

def unwrap_aws(doc):
    for path in (("PolicyVersion", "Document"), ("PolicyDocument",), ("Policy",), ("AssumeRolePolicyDocument",)):
        cur = doc
        for k in path:
            cur = cur.get(k) if isinstance(cur, dict) else None
        if cur is not None:
            return json.loads(cur) if isinstance(cur, str) else cur
    return doc


def aws_is_read(action):
    verb = action.split(":", 1)[-1]
    return verb != "*" and verb.startswith(READ_VERBS)


def lint_aws(doc, file, out):
    doc = unwrap_aws(doc)
    if doc.get("Version") != "2012-10-17":
        out.add("low", file, "Version", "policy Version is not 2012-10-17", "use Version 2012-10-17 (policy variables need it)")
    for i, st in enumerate(as_list(doc.get("Statement"))):
        where = "Statement[%d]%s" % (i, (" Sid=" + st["Sid"]) if st.get("Sid") else "")
        effect = st.get("Effect")
        if effect not in ("Allow", "Deny"):
            out.add("medium", file, where, "missing or invalid Effect", "set Effect to Allow or Deny")
            continue
        if effect == "Deny":
            continue
        actions = [a for a in as_list(st.get("Action"))]
        resources = as_list(st.get("Resource"))
        cond = st.get("Condition") or {}
        principal = st.get("Principal")
        if "NotAction" in st or "NotResource" in st:
            out.add("high", file, where, "Allow with NotAction/NotResource grants everything not listed, including future actions",
                    "list the allowed actions and resources explicitly")
        if principal is not None:
            lint_aws_principal(principal, actions, cond, file, where, out)
        star_res = any(r == "*" for r in resources) or (not resources and principal is None)
        if any(a == "*" for a in actions):
            out.add("high", file, where, "Action '*' grants full administrative access", "list only the actions the workload calls")
            continue
        for a in actions:
            al = a.lower()
            svc, _, verb = al.partition(":")
            if verb == "*":
                sev = "high" if (star_res or svc in SENSITIVE_SERVICES) else "medium"
                out.add(sev, file, where, "service wildcard '%s'%s" % (a, " on Resource '*'" if star_res else ""),
                        "replace with the specific actions used (check the access history for the role)")
            elif "*" in verb and star_res and not aws_is_read(a):
                out.add("medium", file, where, "action wildcard '%s' on Resource '*'" % a, "name the actions and scope the resources")
            if al in ESCALATION:
                if star_res:
                    out.add("high", file, where, "privilege-escalation action '%s' on Resource '*'" % a,
                            "scope to specific ARNs; for iam:PassRole add a Condition on iam:PassedToService")
                elif al == "iam:passrole" and "iam:PassedToService" not in json.dumps(cond):
                    out.add("low", file, where, "iam:PassRole without an iam:PassedToService condition",
                            "add StringEquals iam:PassedToService for the one service that needs the role")
        if star_res and actions and principal is None:
            writes = [a for a in actions if not aws_is_read(a) and a.split(":", 1)[-1] != "*"]
            if writes:
                out.add("medium", file, where, "write actions on Resource '*': %s" % ", ".join(writes[:5]),
                        "scope Resource to the ARNs of the resources this workload owns")
            elif not any(a.split(":", 1)[-1] == "*" for a in actions):
                out.add("low", file, where, "read actions on Resource '*'",
                        "acceptable for actions without resource-level support; otherwise scope it")


def lint_aws_principal(principal, actions, cond, file, where, out):
    values = []
    if principal == "*":
        values = ["*"]
    elif isinstance(principal, dict):
        for k, v in principal.items():
            values += ["%s:%s" % (k, x) for x in as_list(v)]
    public = "*" in values or "AWS:*" in values
    if public and not cond:
        out.add("high", file, where, "Principal '*' without Condition makes the resource public",
                "name the account or role principals, or add conditions (aws:PrincipalOrgID, aws:SourceArn)")
    elif public:
        out.add("medium", file, where, "Principal '*' restricted only by Condition", "confirm the conditions cannot be satisfied by outsiders")
    lower = [a.lower() for a in actions]
    if "sts:assumerolewithwebidentity" in lower:
        cond_text = json.dumps(cond)
        if ":sub" not in cond_text:
            out.add("high", file, where, "web identity trust without a condition on the token subject (:sub)",
                    "restrict :sub to the exact repository, branch or workload, and :aud to the expected audience")
        elif "*" in cond_text and "StringLike" in cond_text:
            out.add("medium", file, where, "web identity subject matched with a wildcard", "narrow the :sub pattern to specific refs or environments")


# ---------------------------------------------------------------------------
# GCP
# ---------------------------------------------------------------------------

def lint_gcp(doc, file, out):
    for i, b in enumerate(doc.get("bindings", [])):
        role = b.get("role", "")
        rl = role.lower()
        members = b.get("members", [])
        where = "bindings[%d] %s" % (i, role)
        conditional = bool(b.get("condition"))
        for m in members:
            if m in ("allUsers", "allAuthenticatedUsers"):
                out.add("high", file, where, "%s granted %s: public access" % (m, role), "remove public members unless the resource is meant to be public")
        if rl in GCP_BASIC:
            sev = GCP_BASIC[rl]
            if any(m.endswith("-compute@developer.gserviceaccount.com") for m in members) and sev == "high":
                msg = "basic role %s on the default compute service account" % role
            else:
                msg = "basic role %s grants broad access to every service in the project" % role
            out.add(sev, file, where, msg, "use predefined or custom roles scoped to the services needed")
        if rl in GCP_ESCALATION and not conditional:
            out.add("high", file, where, "%s at this level allows impersonation or IAM changes" % role,
                    "grant it on the specific service account or resource, or add an IAM condition")
        if rl.endswith("admin") and rl not in GCP_ESCALATION:
            users = [m for m in members if m.startswith("user:")]
            if users:
                out.add("medium", file, where, "admin role granted to individual users (%d)" % len(users),
                        "grant to a group and use time-bound elevation for admin work")
        if rl in ("roles/owner", "roles/editor"):
            continue
        if any(m.startswith("user:") for m in members) and not rl.endswith("admin") and len(members) > 5:
            out.add("low", file, where, "many individual users on one role", "manage membership through groups")


# ---------------------------------------------------------------------------
# Azure
# ---------------------------------------------------------------------------

def az_scope_level(scope):
    s = (scope or "").lower().rstrip("/")
    if s in ("", "/"):
        return "root"
    if "/providers/microsoft.management/managementgroups/" in s and s.count("/") <= 4:
        return "management group"
    parts = s.split("/")
    if len(parts) == 3 and parts[1] == "subscriptions":
        return "subscription"
    if len(parts) == 5 and parts[3] == "resourcegroups":
        return "resource group"
    return "resource"


def lint_azure_assignments(items, file, out):
    for i, a in enumerate(items):
        role = (a.get("roleDefinitionName") or "").lower()
        level = az_scope_level(a.get("scope"))
        ptype = a.get("principalType") or "?"
        name = a.get("principalName") or a.get("principalId") or "?"
        where = "assignment[%d] %s at %s" % (i, a.get("roleDefinitionName"), level)
        if role in AZ_PRIVILEGED and level in ("root", "management group", "subscription"):
            sev = "high" if (ptype == "ServicePrincipal" or role != "contributor" or level != "subscription") else "medium"
            out.add(sev, file, where, "%s %s holds %s at %s scope" % (ptype, name, a.get("roleDefinitionName"), level),
                    "assign a narrower built-in or custom role at resource-group or resource scope; use just-in-time elevation for admins")
        elif role in AZ_PRIVILEGED and ptype == "ServicePrincipal":
            out.add("medium", file, where, "workload identity %s holds %s" % (name, a.get("roleDefinitionName")),
                    "give workloads data-plane or service-specific roles instead of Owner/Contributor")
        if ptype == "User" and level in ("subscription", "management group", "root"):
            out.add("low", file, where, "role assigned directly to a user", "assign to a group")


def lint_azure_role(doc, file, out):
    perms = doc.get("permissions") or [doc]
    scopes = as_list(doc.get("assignableScopes") or doc.get("AssignableScopes"))
    name = doc.get("roleName") or doc.get("Name") or "custom role"
    for p in perms:
        actions = [x.lower() for x in as_list(p.get("actions") or p.get("Actions"))]
        not_actions = as_list(p.get("notActions") or p.get("NotActions"))
        if "*" in actions:
            out.add("high", file, name, "custom role allows '*'%s" % (" (with NotActions)" if not_actions else ""),
                    "list the resource provider operations the workload needs")
        for a in actions:
            if a.startswith("microsoft.authorization/") and (a.endswith("/write") or a.endswith("/*") or a == "microsoft.authorization/*"):
                out.add("high", file, name, "custom role can change role assignments or policies (%s)" % a,
                        "remove Microsoft.Authorization write actions from workload roles")
            elif a.endswith("/*") and a.count("/") == 1:
                out.add("medium", file, name, "provider-wide wildcard %s" % a, "name the resource types and operations")
    if "/" in scopes:
        out.add("medium", file, name, "assignable at tenant root '/'", "limit AssignableScopes to the subscriptions or groups that need it")


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

def detect_and_lint(doc, file, out):
    if isinstance(doc, list) and doc and isinstance(doc[0], dict) and "roleDefinitionName" in doc[0]:
        lint_azure_assignments(doc, file, out)
        return "azure-assignments"
    if isinstance(doc, list):
        kinds = set()
        for d in doc:
            kinds.add(detect_and_lint(d, file, out))
        return ",".join(sorted(k for k in kinds if k))
    if not isinstance(doc, dict):
        return None
    if "bindings" in doc:
        lint_gcp(doc, file, out)
        return "gcp"
    if "roleDefinitionName" in doc:
        lint_azure_assignments([doc], file, out)
        return "azure-assignments"
    if "assignableScopes" in doc or "AssignableScopes" in doc or ("permissions" in doc and "roleName" in doc):
        lint_azure_role(doc, file, out)
        return "azure-role"
    inner = unwrap_aws(doc)
    if isinstance(inner, dict) and "Statement" in inner:
        lint_aws(doc, file, out)
        return "aws"
    return None


def run(paths):
    out = Findings()
    kinds = {}
    for p in paths:
        doc = json.loads(Path(p).read_text(encoding="utf-8"))
        kinds[p] = detect_and_lint(doc, p, out)
        if not kinds[p]:
            out.add("low", p, "-", "format not recognized; nothing checked", "pass an AWS policy, GCP IAM policy or Azure role JSON")
    return out, kinds


def self_test():
    import tempfile
    cases = {
        "aws_admin.json": ({"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "*", "Resource": "*"}]}, "high"),
        "aws_scoped.json": ({"Version": "2012-10-17", "Statement": [{"Sid": "ReadOwnBucket", "Effect": "Allow",
                             "Action": ["s3:GetObject", "s3:PutObject"], "Resource": "arn:aws:s3:::acme-data/*"}]}, None),
        "aws_passrole.json": ({"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": ["iam:PassRole", "s3:PutObject"],
                               "Resource": "*"}]}, "high"),
        "aws_public.json": ({"Policy": json.dumps({"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": "*",
                             "Action": "s3:GetObject", "Resource": "arn:aws:s3:::acme-web/*"}]})}, "high"),
        "aws_oidc.json": ({"Version": "2012-10-17", "Statement": [{"Effect": "Allow",
                           "Principal": {"Federated": "arn:aws:iam::111122223333:oidc-provider/token.example.com"},
                           "Action": "sts:AssumeRoleWithWebIdentity",
                           "Condition": {"StringEquals": {"token.example.com:aud": "sts.amazonaws.com"}}}]}, "high"),
        "gcp.json": ({"bindings": [{"role": "roles/editor", "members": ["serviceAccount:123-compute@developer.gserviceaccount.com"]},
                                   {"role": "roles/storage.objectViewer", "members": ["allUsers"]},
                                   {"role": "roles/iam.serviceAccountTokenCreator", "members": ["group:ci@example.com"]}]}, "high"),
        "gcp_ok.json": ({"bindings": [{"role": "roles/storage.objectViewer", "members": ["serviceAccount:app@acme-prod.iam.gserviceaccount.com"]}]}, None),
        "az_assign.json": ([{"roleDefinitionName": "Contributor", "scope": "/subscriptions/0000", "principalType": "ServicePrincipal", "principalName": "acme-ci"},
                            {"roleDefinitionName": "Reader", "scope": "/subscriptions/0000/resourceGroups/acme-rg", "principalType": "Group"}], "high"),
        "az_role.json": ({"roleName": "acme-ops", "permissions": [{"actions": ["Microsoft.Authorization/roleAssignments/write"]}],
                          "assignableScopes": ["/"]}, "high"),
    }
    with tempfile.TemporaryDirectory() as d:
        for name, (doc, expect) in cases.items():
            p = Path(d) / name
            p.write_text(json.dumps(doc))
            out, kinds = run([str(p)])
            top = max((SEV[f["severity"]] for f in out.items), default=0)
            if expect is None:
                assert top < SEV["medium"], (name, out.items)
            else:
                assert top == SEV[expect], (name, out.items)
            assert kinds[str(p)], name
    print("self-test: ok")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--fail-on", choices=["low", "medium", "high"], default="high")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.files:
        ap.print_help()
        return 2
    try:
        out, kinds = run(args.files)
    except (OSError, json.JSONDecodeError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    items = sorted(out.items, key=lambda f: (-SEV[f["severity"]], f["file"], f["where"]))
    if args.json:
        print(json.dumps({"inputs": kinds, "findings": items}, indent=2))
    else:
        for f in items:
            print("%-6s %s %s: %s\n       fix: %s" % (f["severity"].upper(), f["file"], f["where"], f["message"], f["fix"]))
        counts = {s: sum(1 for f in items if f["severity"] == s) for s in ("high", "medium", "low")}
        print("Summary: %d high, %d medium, %d low (%s)" % (counts["high"], counts["medium"], counts["low"],
                                                           ", ".join("%s=%s" % (k, v) for k, v in kinds.items())))
    return 1 if any(SEV[f["severity"]] >= SEV[args.fail_on] for f in items) else 0


if __name__ == "__main__":
    sys.exit(main())

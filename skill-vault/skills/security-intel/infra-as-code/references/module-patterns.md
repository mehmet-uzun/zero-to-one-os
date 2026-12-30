# Module patterns

Referenced from `SKILL.md` steps 2-4. Examples use one cloud provider for concreteness; the structure is the same for any provider.

## Layout 1: flat root module

Small project, fewer than about 20 resources, one team.

```
infra/
├── versions.tf      # terraform block: required_version, required_providers, backend
├── providers.tf     # provider configuration, default tags
├── main.tf
├── variables.tf
├── outputs.tf
├── locals.tf
└── terraform.tfvars # environment values; never secrets; often untracked
```

```hcl
# versions.tf
terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"          # allows 5.x, blocks 6.0
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
  backend "s3" {}                 # settings supplied per environment, see state-management.md
}

# providers.tf
provider "aws" {
  region = var.region
  default_tags {
    tags = local.common_tags
  }
}

# locals.tf
locals {
  name_prefix = "${var.project}-${var.environment}"
  common_tags = {
    environment = var.environment
    owner       = var.owner_team
    service     = var.project
    cost-center = var.cost_center
    managed-by  = "terraform"
  }
}

# variables.tf
variable "environment" {
  description = "Deployment environment"
  type        = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be dev, staging or prod."
  }
}

variable "vpc_cidr" {
  description = "IPv4 CIDR block for the network"
  type        = string
  default     = "10.0.0.0/16"
  validation {
    condition     = can(cidrhost(var.vpc_cidr, 0))
    error_message = "vpc_cidr must be a valid IPv4 CIDR block."
  }
}

# outputs.tf
output "vpc_id" {
  description = "ID of the network"
  value       = aws_vpc.main.id
}
```

## Layout 2: environments plus modules

```
infra/
├── environments/
│   ├── dev/       {main.tf, backend.tf, terraform.tfvars}
│   ├── staging/   {...}
│   └── prod/      {...}
└── modules/
    ├── network/   {main.tf, variables.tf, outputs.tf, versions.tf, README.md}
    ├── compute/
    └── database/
```

Root module (`environments/dev/main.tf`):

```hcl
module "network" {
  source               = "../../modules/network"
  project              = var.project
  environment          = "dev"
  vpc_cidr             = "10.0.0.0/16"
  public_subnet_cidrs  = { a = "10.0.1.0/24", b = "10.0.2.0/24" }
  private_subnet_cidrs = { a = "10.0.10.0/24", b = "10.0.11.0/24" }
}

module "database" {
  source         = "../../modules/database"
  project        = var.project
  environment    = "dev"
  vpc_id         = module.network.vpc_id
  subnet_ids     = module.network.private_subnet_ids
  instance_class = "db.t3.micro"
}
```

Rules:

- Providers and backends only in roots; a child module declares `required_providers` but no `provider` block. Pass aliased providers explicitly: `providers = { aws = aws.replica }`.
- Children receive values as variables instead of looking them up with hidden data sources; this keeps them testable and their dependencies visible.
- Keep nesting shallow: roots call modules; avoid modules that call further modules unless they are published building blocks.
- Each environment pins the module version it uses (git `?ref=` or registry `version`) so prod can stay behind dev.

## Layout 3: published module

```
terraform-<provider>-<name>/
├── main.tf  variables.tf  outputs.tf  versions.tf  README.md
├── examples/
│   ├── simple/main.tf
│   └── complete/main.tf
└── modules/           # optional sub-modules
```

Semantic version tags, a README with inputs, outputs and an example, working `examples/`, and no provider configuration inside.

Consumer:

```hcl
module "network" {
  source  = "<registry-namespace>/network/aws"
  version = "~> 5.0"
  name    = "acme-prod"
  cidr    = "10.0.0.0/16"
}

module "internal" {
  source = "git::https://git.example.com/acme/tf-modules.git//network?ref=v1.4.0"
}
```

## Wrapper tool for many environments

A wrapper (for example Terragrunt) generates backend configuration from the directory path and wires dependencies between stacks:

```hcl
# root config: one backend definition for every stack
remote_state {
  backend  = "s3"
  generate = { path = "backend.tf", if_exists = "overwrite_terragrunt" }
  config = {
    bucket       = "acme-tf-state"
    key          = "${path_relative_to_include()}/terraform.tfstate"
    region       = "eu-west-1"
    encrypt      = true
    use_lockfile = true
  }
}

# prod/database/terragrunt.hcl
include "root" { path = find_in_parent_folders() }
terraform { source = "../../modules/database" }
dependency "network" { config_path = "../network" }
inputs = {
  vpc_id     = dependency.network.outputs.vpc_id
  subnet_ids = dependency.network.outputs.private_subnet_ids
}
```

Worth it with three or more environments of identical structure or many cross-stack dependencies; otherwise directory isolation is simpler and needs no extra binary.

## Providers: regions, accounts, clouds

```hcl
provider "aws" {
  region = "eu-west-1"
}

provider "aws" {
  alias  = "replica"
  region = "eu-central-1"
}

provider "aws" {
  alias  = "prod"
  region = "eu-west-1"
  assume_role {
    role_arn = "arn:aws:iam::<prod-account-id>:role/<deploy-role>"
  }
}

resource "aws_s3_bucket" "replica" {
  provider = aws.replica
  bucket   = "acme-prod-replica"
}
```

Several clouds in one root only for a concrete requirement (data residency, existing workloads); "avoiding lock-in" alone doubles operational complexity. Share naming and tags through locals and variables across providers.

## for_each versus count

```hcl
# count: identical copies or an on/off toggle
resource "aws_eip" "nat" {
  count  = var.enable_nat ? 1 : 0
  domain = "vpc"
}

# for_each: distinct, keyed resources
variable "buckets" {
  type = map(object({
    versioning     = bool
    lifecycle_days = number
  }))
  default = {
    logs    = { versioning = false, lifecycle_days = 30 }
    backups = { versioning = true, lifecycle_days = 90 }
  }
}

resource "aws_s3_bucket" "this" {
  for_each = var.buckets
  bucket   = "${var.project}-${each.key}"
}

resource "aws_s3_bucket_versioning" "this" {
  for_each = { for k, v in var.buckets : k => v if v.versioning }
  bucket   = aws_s3_bucket.this[each.key].id
  versioning_configuration {
    status = "Enabled"
  }
}
```

With `count`, removing element 0 shifts every index and recreates the rest; with `for_each`, removing a key affects only that resource. Migrating from `count` to `for_each` needs `moved` blocks per element.

## Variable and output patterns

```hcl
variable "database" {
  description = "Database settings"
  type = object({
    engine_version = string
    instance_class = string
    storage_gb     = number
    multi_az       = bool
    backup_days    = optional(number, 7)
  })
}

variable "db_admin_password" {
  description = "Admin password, supplied from the secret store at run time"
  type        = string
  sensitive   = true
}

output "db_endpoint" {
  description = "Database endpoint for application configuration"
  value       = aws_db_instance.main.address
}
```

Prefer a generated password (`random_password`) or a provider-managed master secret over a variable whenever the provider supports it.

## Lifecycle safeguards

```hcl
resource "aws_db_instance" "main" {
  # ...
  deletion_protection = true
  lifecycle {
    prevent_destroy = true
    ignore_changes  = [engine_version]   # only if minor upgrades are applied by the provider itself
  }
}

resource "aws_lb_target_group" "app" {
  # ...
  lifecycle {
    create_before_destroy = true          # replacement without a gap
  }
}
```

## Anti-patterns

| Anti-pattern | Problem | Instead |
|---|---|---|
| God module with 100+ resources | Slow plans, huge blast radius | Split by lifecycle and ownership |
| Circular module dependencies | Graph cannot resolve | Re-cut module boundaries |
| Data sources in child modules | Hidden dependencies, hard to test | Pass values from the root |
| Provider config in child modules | Cannot reuse across accounts or regions | Providers in roots only |
| Hardcoded values | Not reusable | Variables with validation |
| Missing outputs | Consumers cannot reference resources | Output IDs and endpoints |
| Variables without descriptions | Callers guess | Describe every variable |
| Committed tfvars with secrets | Secret leak | Secret store, environment variables |
| Unpinned modules or providers | Surprise upgrades | `~>` constraints, `?ref=`, lock file |

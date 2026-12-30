---
name: devops-cloud-supabase
description: >-
  Docker, Supabase (Auth, Migration, Edge Functions, Postgres RLS), Cloudflare
  Workers, yerel self-host servisler (SearXNG, Firecrawl, Postiz, n8n, Langfuse)
  ve CI/CD altyapi yonetimi icin kullan.
---

# DevOps, Supabase/Postgres, Cloudflare & Self-Host

## 1. Supabase & Veritabani Guvenlik Kurallari

- Canli uretim projesine varsayilan baglanma; once gelistirme projesi ve `read_only=true` modunda semayi incele.
- API'ye acik her tabloda **Row Level Security (RLS)** acik olmali; `service_role` anahtari istemci koduna asla girmemeli.
- Migration uygulamadan once geri alma (down migration) planini goster ve onay al.

## 2. Docker, Cloudflare, n8n & Self-Host

- `n8n` tarafinda cakisma olmamasi icin yalniz tek bir paket/desen sec; webhook ve izinleri denetle.
- Yerel servisler icin `~/bin/selfhost status|up|down|logs` kullan (SearXNG `127.0.0.1:8888`, Firecrawl `127.0.0.1:3002`, Langfuse `localhost:3000`).
- **Kasa Uzmanlari:** `z2o_route.py --query "docker supabase postgres cloudflare n8n"` ile `skill-vault/skills/devops-cloud/` altindaki resmi Docker, Supabase, Postgres ve Cloudflare skilllerini ac.

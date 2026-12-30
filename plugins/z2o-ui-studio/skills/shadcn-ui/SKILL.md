---
name: shadcn-ui
description: >-
  shadcn/ui bilesen kurulumu, semantik CSS tema token tutarliligi, Tailwind CSS
  degiskenleri ve Radix erisilebilirlik standartlari icin kullan.
---

# shadcn/ui Bilesen & Token Tutarliligi

1. **Mevcut Sistemi Oku:** Proje kokunde `components.json`, `globals.css` (`--background`, `--foreground`, `--primary`, `--muted`, `--radius`) ve `components/ui/` klasorunu incele; var olan bileseni sifirdan yazma.
2. **CLI Onceligi:** Yeni resmi bilesen eklerken `npx shadcn@latest add <component>` kullan.
3. **Semantik Token Disiplini:** Sabit renk (`bg-[#7c3aed]`) yerine `bg-primary`, `text-muted-foreground`, `border-border`, `bg-card` ve `cn()` yardimcisini kullan.
4. **Erisilebilirlik & Dogrulama:** `focus-visible:ring-*`, ARIA etiketleri ve `react-hook-form` + `zod` hata baglantilarini koru; degisiklik sonrasi `/browser` ile masaustu ve mobil dogrula.
5. **Kasa Uzmanlari:** Poster, slayt ve tasarim sistemi icin `skill-vault/skills/ui-studio/` icindeki `canvas-design`, `theme-factory`, `ui-ux-pro-max` ve `slides` skilllerini oku.

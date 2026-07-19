# Git İş Akışı

## Branch Stratejisi

- **`main`** — her zaman deploy edilebilir durumda tutulur.
- **`phase/faz-N-<kisa-aciklama>`** — her faz kendi branch'inde geliştirilir; faz tamamlanınca `main`'e merge edilir. Örnek: `phase/faz-7-authentication`.
- Faz içi düzeltmeler için ayrı branch açmaya gerek yoktur; faz branch'i üzerinde devam edilir.

## Commit Formatı (Conventional Commits)

```
<tip>(<kapsam>): <kısa açıklama>

<opsiyonel gövde>

Faz: N
```

**Tipler:** `feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `ci`

**Örnek:**

```
feat(auth): JWT access ve refresh token akışı eklendi

Faz: 7
```

## Commit Kuralı

- Her faz sonunda tek, temiz bir commit atılır (faz büyükse mantıksal alt commit'ler kabul edilir, ancak her biri kendi içinde çalışır durumda olmalıdır).
- Commit mesajında hangi faz olduğu (`Faz: N`) her zaman belirtilir.
- Yarım kalan veya çalışmayan kod commit edilmez.
- Merge, `main`'e sadece faz kabul kriterleri karşılandıktan sonra yapılır.

## Pull Request (varsa)

- PR başlığı commit formatına benzer şekilde `<tip>(<kapsam>): <açıklama>` olur.
- PR açıklamasında ilgili faz numarası ve kabul kriterlerinin karşılandığına dair kısa bir liste yer alır.

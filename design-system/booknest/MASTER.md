# BookNest — Design System Master File

> **Quy tắc sử dụng:** Khi build một trang cụ thể, kiểm tra `design-system/booknest/pages/[page].md` trước.
> Nếu file đó tồn tại, rules của nó **override** file Master này.
> Nếu không, tuân thủ hoàn toàn file Master này.

---

**Project:** BookNest — Thiên Đường Sách  
**Stack:** Django (Jinja2-style templates) + Tailwind CSS v4 (Browser CDN)  
**CDN:** `<script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"></script>`  
**Style:** Vibrant & Block-based + Glassmorphism  
**Language:** Vietnamese UI, UTF-8  
**Last Updated:** 2025-03  

---

## 1. Color Palette

> Bộ màu chủ đạo: **Violet-Pink** (primary/secondary) + **Cyan** (accent/CTA) trên nền trắng-tím nhạt.

| Role              | Hex         | Tên biến CSS             | Ghi chú                            |
|-------------------|-------------|--------------------------|-------------------------------------|
| Primary           | `#7C3AED`   | `--color-primary`        | Violet 600 — màu chủ                |
| Primary Light     | `#A78BFA`   | `--color-primary-light`  | Violet 400 — hover, tint            |
| Primary Dark      | `#5B21B6`   | `--color-primary-dark`   | Violet 800 — pressed                |
| Secondary         | `#EC4899`   | `--color-secondary`      | Pink 500 — gradient pair            |
| Secondary Light   | `#F9A8D4`   | `--color-secondary-light`| Pink 300 — blob, tint               |
| CTA / Accent      | `#06B6D4`   | `--color-cta`            | Cyan 500 — call-to-action           |
| CTA Dark          | `#0891B2`   | `--color-cta-dark`       | Cyan 600 — CTA hover                |
| Background        | `#FAF5FF`   | `--color-bg`             | Purple 50 — page background         |
| Surface (glass)   | `rgba(255,255,255,0.60)` | `--color-surface` | Glass card base              |
| Text Primary      | `#1E1B4B`   | `--color-text`           | Indigo 950 — headings, body         |
| Text Muted        | `#6B7280`   | `--color-muted`          | Gray 500 — sub-text, labels         |
| Text Faint        | `#9CA3AF`   | —                        | Gray 400 — placeholders, disabled   |
| Error             | `#EF4444`   | —                        | Red 500                             |
| Success           | `#22C55E`   | —                        | Green 500                           |
| Warning           | `#F59E0B`   | —                        | Amber 500                           |

### Gradient chính

```
/* Heading gradient — dùng cho gradient-text */
background: linear-gradient(135deg, #7C3AED 0%, #EC4899 60%, #06B6D4 100%);

/* Button primary */
background: linear-gradient(135deg, #7C3AED, #EC4899);

/* Button CTA */
background: linear-gradient(135deg, #06B6D4, #0891B2);

/* Hero / CTA banner full */
background: linear-gradient(135deg, #7C3AED 0%, #EC4899 60%, #06B6D4 100%);
```

### Mesh Background (trang chủ & nền chung)

```css
.mesh-bg {
  background-color: #FAF5FF;
  background-image:
    radial-gradient(ellipse 80% 60% at 10% 10%,  rgba(167,139,250,0.35) 0%, transparent 60%),
    radial-gradient(ellipse 70% 50% at 90%  5%,  rgba(236,72,153,0.25)  0%, transparent 55%),
    radial-gradient(ellipse 60% 70% at 80% 90%,  rgba(124,58,237,0.20)  0%, transparent 60%),
    radial-gradient(ellipse 80% 50% at 20% 95%,  rgba(249,168,212,0.30) 0%, transparent 60%),
    radial-gradient(ellipse 50% 40% at 55% 50%,  rgba(6,182,212,0.10)   0%, transparent 50%);
}
```

---

## 2. Typography

| Role         | Font           | Weight         | Google Fonts                          |
|--------------|----------------|----------------|---------------------------------------|
| Heading      | Roboto Slab    | 300–800        | `family=Roboto+Slab:wght@300;400;500;600;700;800` |
| Body / UI    | Roboto         | 300–700        | `family=Roboto:wght@300;400;500;700`  |

```html
<link href="https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500;700&family=Roboto+Slab:wght@300;400;500;600;700;800&display=swap" rel="stylesheet" />
```

```css
/* Tailwind @theme tokens */
--font-heading: 'Roboto Slab', serif;
--font-body:    'Roboto', sans-serif;

/* Áp dụng */
body                        { font-family: var(--font-body); }
h1, h2, h3, h4, h5, h6,
.font-heading               { font-family: var(--font-heading); }
```

### Type Scale

| Token       | Size         | Weight | Dùng cho                          |
|-------------|--------------|--------|-----------------------------------|
| Display     | 4–6xl        | 800    | Hero headlines                    |
| H1          | 3–4xl        | 700–800| Page titles                       |
| H2          | 2–3xl        | 700    | Section headings                  |
| H3          | xl–2xl       | 600–700| Card titles, sub-sections         |
| Body Large  | lg (18px)    | 400    | Hero sub-text                     |
| Body        | sm–base      | 400    | Paragraphs, descriptions          |
| Caption     | xs (12px)    | 400–500| Labels, badges, meta              |
| Micro       | 10px         | 500–600| Badge text, tiny labels           |

---

## 3. Spacing & Layout

```css
/* Spacing tokens */
--space-xs:  4px  / 0.25rem   /* icon internal gap */
--space-sm:  8px  / 0.5rem    /* inline gaps */
--space-md:  16px / 1rem      /* standard padding */
--space-lg:  24px / 1.5rem    /* section padding */
--space-xl:  32px / 2rem      /* large gaps */
--space-2xl: 48px / 3rem      /* section margins */
--space-3xl: 64px / 4rem      /* hero padding */
```

| Rule                     | Value                            |
|--------------------------|----------------------------------|
| Max content width        | `max-w-7xl` (1280px)             |
| Page horizontal padding  | `px-4 sm:px-6`                   |
| Navbar height offset     | `5.5rem` (`.page-content`)       |
| Navbar floating position | `top: 0.875rem; left/right: 1rem`|
| Card border-radius       | `rounded-2xl` (16px) or `rounded-3xl` (24px) |
| Button border-radius     | `rounded-xl` (12px)              |
| Badge border-radius      | `rounded-full` (9999px)          |
| Grid gap                 | `gap-5` hoặc `gap-6`             |
| Section bottom spacing   | `pb-16` (64px)                   |

---

## 4. Glass / Surface System

### `.glass` — Container lớn (hero, page sections)

```css
.glass {
  background: rgba(255,255,255,0.55);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  border: 1px solid rgba(255,255,255,0.70);
  box-shadow: 0 8px 32px rgba(124,58,237,0.08);
}
```

### `.glass-card` — Cards tương tác (book cards, summary panels)

```css
.glass-card {
  background: rgba(255,255,255,0.60);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border: 1px solid rgba(167,139,250,0.25);
  box-shadow:
    0 4px 24px rgba(124,58,237,0.08),
    inset 0 1px 0 rgba(255,255,255,0.90);
  transition: transform 200ms ease, box-shadow 200ms ease, border-color 200ms ease;
}
.glass-card:hover {
  transform: translateY(-3px);
  box-shadow:
    0 12px 40px rgba(124,58,237,0.15),
    inset 0 1px 0 rgba(255,255,255,0.90);
  border-color: rgba(167,139,250,0.50);
}
```

> ⚠️ Không dùng opacity quá thấp (< 0.50) cho glass trong light mode — text sẽ mất contrast.

---

## 5. Component Specs

### Buttons

#### `.btn-primary` — gradient violet→pink

```css
.btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  padding: 0.625rem 1.375rem;
  border-radius: 0.75rem;
  font-family: var(--font-heading);
  font-weight: 600;
  font-size: 0.875rem;
  color: #fff;
  background: linear-gradient(135deg, #7C3AED, #EC4899);
  border: none;
  cursor: pointer;
  text-decoration: none;
  white-space: nowrap;
  box-shadow: 0 4px 15px rgba(124,58,237,0.35);
  transition: opacity 200ms ease, transform 150ms ease, box-shadow 200ms ease;
}
.btn-primary:hover {
  opacity: 0.88;
  transform: translateY(-1px);
  box-shadow: 0 6px 20px rgba(124,58,237,0.45);
}
.btn-primary:active { transform: translateY(0); }
```

#### `.btn-cta` — gradient cyan

```css
.btn-cta {
  /* same base as btn-primary */
  background: linear-gradient(135deg, #06B6D4, #0891B2);
  box-shadow: 0 4px 15px rgba(6,182,212,0.30);
}
.btn-cta:hover {
  box-shadow: 0 6px 20px rgba(6,182,212,0.40);
}
```

#### `.btn-ghost` — outline violet

```css
.btn-ghost {
  /* same base */
  color: #7C3AED;
  background: rgba(124,58,237,0.08);
  border: 1.5px solid rgba(124,58,237,0.25);
  box-shadow: none;
}
.btn-ghost:hover {
  background: rgba(124,58,237,0.15);
  border-color: rgba(124,58,237,0.50);
  transform: translateY(-1px);
}
```

### Badges

```css
.badge {
  display: inline-flex;
  align-items: center;
  padding: 0.2rem 0.65rem;
  border-radius: 9999px;
  font-size: 0.7rem;        /* ~10-11px */
  font-weight: 600;
  font-family: var(--font-heading);
  letter-spacing: 0.03em;
}

/* Variants */
.badge-purple { background: rgba(124,58,237,0.12); color: #7C3AED;  border: 1px solid rgba(124,58,237,0.20); }
.badge-pink   { background: rgba(236,72,153,0.10); color: #BE185D;  border: 1px solid rgba(236,72,153,0.20); }
.badge-cyan   { background: rgba(6,182,212,0.10);  color: #0E7490;  border: 1px solid rgba(6,182,212,0.20);  }
.badge-red    { background: rgba(239,68,68,0.10);  color: #DC2626;  border: 1px solid rgba(239,68,68,0.20);  }
.badge-green  { background: rgba(34,197,94,0.10);  color: #15803D;  border: 1px solid rgba(34,197,94,0.20);  }
```

**Dùng khi nào:**
- `badge-purple` — ID sách, tag chung, thể loại
- `badge-pink` — "Sắp hết hàng", "Nổi bật"
- `badge-cyan` — Mã giỏ hàng, thông tin phụ
- `badge-red` — "Hết hàng"
- `badge-green` — "Còn hàng", "Miễn phí", "Đặt hàng thành công"

### Form Inputs

```css
/* Base input style (inline style vì Tailwind v4 CDN) */
background: rgba(255,255,255,0.70);
border: 1.5px solid rgba(167,139,250,0.30);
border-radius: 0.75rem;   /* rounded-xl */
padding: 0.625rem 1rem;
backdrop-filter: blur(8px);
font-size: 0.875rem;
color: #1E1B4B;
transition: border-color 200ms ease, box-shadow 200ms ease;

/* Focus */
border-color: rgba(124,58,237,0.55);
box-shadow: 0 0 0 3px rgba(124,58,237,0.10);

/* Error */
border-color: rgba(239,68,68,0.50);

/* Icon prefix padding */
padding-left: 2.5rem;   /* pl-10 */
```

### Quantity Stepper (dùng trong cart, book detail)

```css
.qty-btn {
  width: 2rem;
  height: 2rem;
  border-radius: 0.5rem;
  border: 1.5px solid rgba(124,58,237,0.25);
  background: rgba(255,255,255,0.70);
  color: #7C3AED;
  font-weight: 700;
  font-size: 1.1rem;
  cursor: pointer;
  transition: background 200ms ease, border-color 200ms ease, transform 150ms ease;
}
.qty-btn:hover {
  background: rgba(124,58,237,0.12);
  border-color: rgba(124,58,237,0.50);
  transform: scale(1.10);
}
.qty-btn:active { transform: scale(0.95); }
```

### Divider

```css
.divider-gradient {
  height: 1px;
  background: linear-gradient(
    90deg,
    transparent,
    rgba(124,58,237,0.30),
    rgba(236,72,153,0.30),
    transparent
  );
}
```

### Gradient Text

```css
.gradient-text {
  background: linear-gradient(135deg, #7C3AED 0%, #EC4899 60%, #06B6D4 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
```

---

## 6. Navbar

```
Position:  fixed, floating
Top:       0.875rem (14px)
Left/Right: 1rem (16px)
Border-radius: 1.25rem (20px)
Class: .navbar .glass
Z-index: 50

Nội dung:
  [Logo + Tên] | [Home] [Danh mục] | [Cart icon + badge] [User pill] [Logout]
                                       (nếu chưa đăng nhập: [Login] [Register btn])

Cart badge: absolute -top-2 -right-2, gradient EC4899→7C3AED, hiển thị cart_count
User pill: glass-card, avatar icon gradient, truncate tên tối đa 100px
Page offset: .page-content { padding-top: 5.5rem }
```

---

## 7. Toast / Notification System

### Django Messages Toast (base.html.j2)

- Vị trí: `fixed top-24 right-4 z-[100]`
- Animation: slide in từ phải (`translateX(2rem)` → `translateX(0)`), delay 120ms mỗi toast
- Auto-dismiss: 4000ms
- Có nút ✕ đóng thủ công

| Tag       | Background                        | Border                           | Text color     |
|-----------|-----------------------------------|----------------------------------|----------------|
| `success` | `rgba(34,197,94,0.12)`           | `rgba(34,197,94,0.30)`          | `green-800`    |
| `error`   | `rgba(239,68,68,0.10)`           | `rgba(239,68,68,0.25)`          | `red-700`      |
| default   | `rgba(124,58,237,0.10)`          | `rgba(124,58,237,0.25)`         | `#1E1B4B`      |

### Local Toast (books.html.j2)

- Vị trí: `fixed bottom-6 right-6 z-50`
- Dùng cho "Đã thêm vào giỏ" — không cần server round-trip
- Animation: `translateY(20px)` → `translateY(0)` / 250ms

---

## 8. Book Cover Image

```
Source: Open Library Covers API
URL pattern: https://covers.openlibrary.org/b/title/{title-slug}-M.jpg

Helper (Python):
  slug = urllib.parse.quote(title.replace(" ", "-"), safe="-")
  url  = f"https://covers.openlibrary.org/b/title/{slug}-M.jpg"

Fallback: SVG book icon (stroke #7C3AED, opacity 0.25–0.30)
Loading:  style="opacity:0" → onload="this.style.opacity='1'"
Error:    onerror="this.style.display='none'"
```

---

## 9. Decorative Blobs

Dùng trong hero sections và các glass panels lớn để tạo chiều sâu:

```html
<!-- Top-right blob (violet) -->
<div class="absolute -top-16 -right-16 w-64 h-64 rounded-full pointer-events-none opacity-20-30"
     style="background: radial-gradient(circle, #A78BFA, transparent 70%);"></div>

<!-- Bottom-left blob (pink) -->
<div class="absolute -bottom-20 -left-10 w-72 h-72 rounded-full pointer-events-none opacity-15-20"
     style="background: radial-gradient(circle, #F9A8D4, transparent 70%);"></div>
```

---

## 10. Stock Badge Rules

| Điều kiện         | Badge           | Text                    |
|-------------------|-----------------|-------------------------|
| `stock == 0`      | `badge-red`     | "Hết hàng"              |
| `stock <= 5`      | `badge-pink`    | "Sắp hết (N)"           |
| `stock > 5`       | `badge-green`   | "Còn hàng" / "Còn N"   |

---

## 11. Animation Tokens

```css
/* Transition durations */
--dur-fast:   150ms   /* button press, scale */
--dur-normal: 200ms   /* hover color, border */
--dur-slow:   300ms   /* image fade-in, card appear */
--dur-toast:  250ms   /* toast slide */

/* Easing */
--ease-default: ease
--ease-spring:  cubic-bezier(0.34, 1.56, 0.64, 1)  /* dùng cho scale pop */

/* Card entrance animation */
@keyframes slideInUp {
  from { opacity: 0; transform: translateY(14px); }
  to   { opacity: 1; transform: translateY(0); }
}

/* Cart item remove */
transition: opacity 230ms ease, transform 230ms ease;
opacity: 0; transform: translateX(-18px);

/* prefers-reduced-motion: tất cả animation/transition → 0.01ms */
```

---

## 12. Scrollbar

```css
::-webkit-scrollbar       { width: 6px; }
::-webkit-scrollbar-track { background: #FAF5FF; }
::-webkit-scrollbar-thumb {
  background: linear-gradient(180deg, #A78BFA, #F9A8D4);
  border-radius: 9999px;
}
```

---

## 13. Focus Ring

```css
:focus-visible {
  outline: 2px solid #7C3AED;
  outline-offset: 2px;
  border-radius: 4px;
}
```

---

## 14. Page-by-Page Specs

### `home.html.j2`
- **Hero:** `.glass rounded-3xl`, 2-col grid (copy + stats mini-cards), decorative blobs
- **Stats mini-cards:** 2×2 grid, glass-card, icon gradient tint background
- **Featured Books:** 4-col grid (`lg:grid-cols-4`), book cards với cover image + badge + giá
- **Why Us:** 3 feature cards trong `.glass` panel
- **CTA Banner:** Full gradient background (`linear-gradient 7C3AED→EC4899→06B6D4`), white text

### `books.html.j2`
- **Header:** `.glass rounded-3xl`, search input bên phải, filter chips bên dưới
- **Filter chips:** `.filter-btn` / `.filter-btn.active` — violet khi active
- **Grid:** `grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4`, `gap-5`
- **Card:** glass-card, cover 44 (h-44), stock badge, ID badge, price + "Thêm" button
- **Empty state:** SVG icon + message + "Xoá bộ lọc" button
- **JS:** Client-side filter + search trên `ALL_BOOKS` JSON từ context

### `book_detail.html.j2`
- **Layout:** 2-col grid (`lg:grid-cols-2`), cover bên trái (h-380px), info bên phải
- **Cover:** Real image fade-in + fallback SVG + pattern overlay khi loading
- **Trust strip:** 3 mini glass-card icons (Chính hãng / Giao nhanh / Đổi trả)
- **Price block:** glass-card, gradient text giá, qty stepper
- **Add to cart:** POST form nếu đã đăng nhập; redirect to login nếu chưa

### `cart.html.j2`
- **Layout:** `lg:grid-cols-3`, items list (2/3) + summary sidebar (1/3, sticky)
- **Item card:** cover thumbnail (link), tên/tác giả thật, qty stepper (form POST thật), subtotal, remove form
- **Remove animation:** slide-out `-18px` + opacity 0 trước khi submit form
- **Summary sidebar:** per-item list với subtotal, grand total `floatformat:0`₫, checkout form
- **Empty state:** icon + message + link về book list

### `checkout_success.html.j2`
- **Hero:** glass panel centered, success icon gradient, stats: [đầu sách | #khách hàng | tổng tiền]
- **Order items:** cover thumbnail + tên + tác giả + badge x{qty} + subtotal
- **Grand total row:** glass-card, gradient-text
- **Shipping info:** 2-col grid
- **Progress steps:** 4 bước (Xác nhận → Đóng gói → Vận chuyển → Đã nhận)
- **Actions:** btn-primary (Về trang chủ) + btn-ghost (Tiếp tục mua sắm)

### `login.html.j2` / `register.html.j2`
- **Layout:** max-w-md centered, `.glass rounded-3xl`
- **Inputs:** icon prefix, glassmorphic border, error highlight đỏ
- **Password toggle:** eye SVG icon, JS togglePassword()
- **Submit:** btn-primary full width

---

## 15. Anti-Patterns ❌

| Forbidden                   | Thay bằng                                      |
|-----------------------------|------------------------------------------------|
| Emoji dùng làm icon         | SVG inline (Heroicons / Lucide style)          |
| Thiếu `cursor-pointer`      | Thêm vào mọi element có thể click             |
| Hover gây layout shift      | Dùng `opacity` / `box-shadow` thay vì `scale` lớn |
| Text contrast thấp          | Tối thiểu 4.5:1 — dùng `#1E1B4B` cho body text|
| Transition tức thì          | Luôn dùng 150–300ms ease                      |
| Focus state ẩn              | Giữ `:focus-visible` outline violet           |
| Glass opacity < 0.50        | Tối thiểu `rgba(255,255,255,0.55)`            |
| Màu vàng/cam làm primary    | Chỉ dùng violet-pink-cyan palette             |
| Sticky navbar không offset  | Luôn thêm `.page-content { padding-top: 5.5rem }` |

---

## 16. Pre-Delivery Checklist

- [ ] Không có emoji dùng làm icon — chỉ SVG
- [ ] Tất cả element click/hover có `cursor-pointer`
- [ ] Hover states mượt mà 150–300ms
- [ ] Light mode text contrast ≥ 4.5:1
- [ ] Focus states visible (`:focus-visible` violet)
- [ ] `prefers-reduced-motion` được respect
- [ ] Responsive: 375px / 768px / 1024px / 1440px
- [ ] Không có horizontal scroll trên mobile
- [ ] Nội dung không bị che bởi fixed navbar
- [ ] Màu palette đúng — không dùng màu ngoài bảng trên
- [ ] Cart badge hiển thị đúng `cart_count` từ context
- [ ] Django messages hiển thị qua toast system
- [ ] Cover image có fallback SVG khi lỗi
- [ ] Giá hiển thị `floatformat:0`₫ (không có decimal)
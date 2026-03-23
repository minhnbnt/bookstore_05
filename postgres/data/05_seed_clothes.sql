-- Seed data for clothes-service
-- Run this after clothes-service migrations are complete.
-- Target DB: clothes_service_db

BEGIN;

-- Remove deprecated sample item if it exists
DELETE FROM app_stocklog
WHERE variant_id IN (
    SELECT id FROM app_clothingvariant
    WHERE clothing_item_id IN (
        SELECT id FROM app_clothingitem WHERE name = 'Ao Thun Basic Cotton Unisex'
    )
);

DELETE FROM app_clothingvariant
WHERE clothing_item_id IN (
    SELECT id FROM app_clothingitem WHERE name = 'Ao Thun Basic Cotton Unisex'
);

DELETE FROM app_clothingitem
WHERE name = 'Ao Thun Basic Cotton Unisex';

-- 1) Categories
INSERT INTO app_clothingcategory (name, slug, description, parent_id, created_at)
VALUES
    ('Ao Thun', 'ao-thun', 'Ao thun basic va graphic cho nam nu.', NULL, NOW()),
    ('Ao So Mi', 'ao-so-mi', 'Ao so mi cong so va casual.', NULL, NOW()),
    ('Quan Dai', 'quan-dai', 'Quan dai denim va kaki.', NULL, NOW()),
    ('Vay', 'vay', 'Vay midi va vay suong de phoi do.', NULL, NOW()),
    ('Giay', 'giay', 'Giay sneaker va giay di pho.', NULL, NOW())
ON CONFLICT (slug)
DO UPDATE SET
    name = EXCLUDED.name,
    description = EXCLUDED.description;

-- 2) Clothing items with real image URLs
INSERT INTO app_clothingitem (
    name,
    category_id,
    price,
    material,
    description,
    image_url,
    search_name,
    is_available,
    created_at,
    updated_at
)
SELECT
    seed.name,
    cat.id,
    seed.price,
    seed.material,
    seed.description,
    seed.image_url,
    seed.search_name,
    seed.is_available,
    NOW(),
    NOW()
FROM (
    VALUES
        (
            'Ao So Mi Oxford Trang',
            'ao-so-mi',
            349000.00,
            'linen',
            'Ao so mi tay dai chat vai thoang, phu hop di lam va di choi.',
            'https://images.unsplash.com/photo-1602810319428-019690571b5b?auto=format&fit=crop&w=1200&q=80',
            'white oxford shirt',
            TRUE
        ),
        (
            'Quan Jean Slim Fit Xanh Dam',
            'quan-dai',
            459000.00,
            'denim',
            'Jean slim fit co do co gian nhe, de ket hop voi nhieu outfit.',
            'https://images.unsplash.com/photo-1542272604-787c3835535d?auto=format&fit=crop&w=1200&q=80',
            'slim fit dark blue jeans',
            TRUE
        ),
        (
            'Vay Midi Hoa Nhe',
            'vay',
            429000.00,
            'blend',
            'Vay midi form suong, hoa tiet nhe, phu hop di lam va cuoi tuan.',
            'https://images.unsplash.com/photo-1496747611176-843222e1e57c?auto=format&fit=crop&w=1200&q=80',
            'floral midi dress',
            TRUE
        ),
        (
            'Sneaker Trang Urban Move',
            'giay',
            799000.00,
            'polyester',
            'Sneaker de em, tong trong luong nhe, di bo va di chuyen hang ngay.',
            'https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=1200&q=80',
            'white urban sneaker',
            TRUE
        )
) AS seed(name, category_slug, price, material, description, image_url, search_name, is_available)
JOIN app_clothingcategory cat ON cat.slug = seed.category_slug
WHERE NOT EXISTS (
    SELECT 1 FROM app_clothingitem i WHERE i.name = seed.name
);

-- 3) Variants and stock
INSERT INTO app_clothingvariant (
    clothing_item_id,
    size,
    color,
    stock,
    sku,
    is_active,
    created_at,
    updated_at
)
SELECT
    item.id,
    seed.size,
    seed.color,
    seed.stock,
    seed.sku,
    TRUE,
    NOW(),
    NOW()
FROM (
    VALUES
        ('Ao So Mi Oxford Trang', 'M', 'white', 10, 'SHIRT-OXFORD-WHT-M'),
        ('Ao So Mi Oxford Trang', 'L', 'blue', 8, 'SHIRT-OXFORD-BLU-L'),
        ('Quan Jean Slim Fit Xanh Dam', 'M', 'blue', 14, 'JEAN-SLIM-BLU-M'),
        ('Quan Jean Slim Fit Xanh Dam', 'L', 'navy', 9, 'JEAN-SLIM-NVY-L'),
        ('Vay Midi Hoa Nhe', 'S', 'pink', 7, 'DRESS-MIDI-PNK-S'),
        ('Vay Midi Hoa Nhe', 'M', 'multicolor', 6, 'DRESS-MIDI-MULTI-M'),
        ('Sneaker Trang Urban Move', 'EU41', 'white', 11, 'SNKR-URBAN-WHT-EU41'),
        ('Sneaker Trang Urban Move', 'EU42', 'white', 9, 'SNKR-URBAN-WHT-EU42')
) AS seed(item_name, size, color, stock, sku)
JOIN app_clothingitem item ON item.name = seed.item_name
WHERE NOT EXISTS (
    SELECT 1 FROM app_clothingvariant v WHERE v.sku = seed.sku
);

COMMIT;

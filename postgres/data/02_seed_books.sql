-- ══════════════════════════════════════════════
--  Seed: book_service_db
--  Drop toàn bộ data cũ, insert 24 đầu sách mới
--
--  Chạy thủ công sau khi migrate xong:
--    podman exec -i bookstore_05-postgres-1 psql -U postgres -d book_service_db < postgres/data/02_seed_books.sql
-- ══════════════════════════════════════════════

TRUNCATE TABLE app_book RESTART IDENTITY CASCADE;

INSERT INTO app_book (title, author, price, stock, search_name, is_available, created_at, updated_at) VALUES
  -- Văn học Việt Nam
  ('Mắt Biếc',                          'Nguyễn Nhật Ánh',            72000,  30, 'Mat Biec Nguyen Nhat Anh',                                                       TRUE, NOW(), NOW()),
  ('Tôi Thấy Hoa Vàng Trên Cỏ Xanh',   'Nguyễn Nhật Ánh',            78000,  35, 'The Yellow Flowers on the Green Grass Nguyen Nhat Anh',                           TRUE, NOW(), NOW()),
  ('Cho Tôi Xin Một Vé Đi Tuổi Thơ',   'Nguyễn Nhật Ánh',            68000,  20, 'A Ticket to Childhood Nguyen Nhat Anh',                                           TRUE, NOW(), NOW()),
  ('Số Đỏ',                             'Vũ Trọng Phụng',             55000,  14, 'Dumb Luck Vu Trong Phung',                                                       TRUE, NOW(), NOW()),
  ('Chí Phèo',                          'Nam Cao',                    48000,  18, 'Chi Pheo Nam Cao',                                                               TRUE, NOW(), NOW()),

  -- Văn học nước ngoài
  ('Nhà Giả Kim',                       'Paulo Coelho',               89000,  25, 'The Alchemist Paulo Coelho',                                                     TRUE, NOW(), NOW()),
  ('Hoàng Tử Bé',                       'Antoine de Saint-Exupéry',   55000,  42, 'The Little Prince Antoine de Saint-Exupery',                                      TRUE, NOW(), NOW()),
  ('Không Gia Đình',                    'Hector Malot',               65000,  22, 'Nobody''s Boy Hector Malot',                                                      TRUE, NOW(), NOW()),
  ('Cây Cam Ngọt Của Tôi',              'José Mauro de Vasconcelos',  82000,  28, 'My Sweet Orange Tree Jose Mauro de Vasconcelos',                                  TRUE, NOW(), NOW()),
  ('Bố Già',                            'Mario Puzo',                145000,  11, 'The Godfather Mario Puzo',                                                       TRUE, NOW(), NOW()),
  ('1984',                              'George Orwell',              95000,   7, '1984 George Orwell',                                                             TRUE, NOW(), NOW()),
  ('The Great Gatsby',                  'F. Scott Fitzgerald',        85000,   6, 'The Great Gatsby F. Scott Fitzgerald',                                            TRUE, NOW(), NOW()),
  ('Harry Potter và Hòn Đá Phù Thủy',  'J.K. Rowling',              139000,  50, 'Harry Potter and the Philosopher''s Stone J.K. Rowling',                           TRUE, NOW(), NOW()),
  ('Sherlock Holmes Toàn Tập',          'Arthur Conan Doyle',        199000,   9, 'The Complete Sherlock Holmes Arthur Conan Doyle',                                  TRUE, NOW(), NOW()),
  ('Dune',                              'Frank Herbert',             135000,  18, 'Dune Frank Herbert',                                                             TRUE, NOW(), NOW()),

  -- Kỹ năng & Phát triển bản thân
  ('Đắc Nhân Tâm',                      'Dale Carnegie',              75000,   3, 'How to Win Friends and Influence People Dale Carnegie',                            TRUE, NOW(), NOW()),
  ('Atomic Habits',                     'James Clear',               110000,   0, 'Atomic Habits James Clear',                                                      FALSE, NOW(), NOW()),
  ('Tư Duy Nhanh Và Chậm',             'Daniel Kahneman',           120000,  12, 'Thinking Fast and Slow Daniel Kahneman',                                          TRUE, NOW(), NOW()),
  ('Sapiens: Lược Sử Loài Người',       'Yuval Noah Harari',         150000,   8, 'Sapiens A Brief History of Humankind Yuval Noah Harari',                           TRUE, NOW(), NOW()),
  ('Đừng Bao Giờ Đi Ăn Một Mình',      'Keith Ferrazzi',             98000,  16, 'Never Eat Alone Keith Ferrazzi',                                                  TRUE, NOW(), NOW()),

  -- Lập trình & Công nghệ
  ('Clean Code',                        'Robert C. Martin',          185000,   2, 'Clean Code Robert C. Martin',                                                    TRUE, NOW(), NOW()),
  ('The Pragmatic Programmer',          'Andrew Hunt',               200000,   5, 'The Pragmatic Programmer Andrew Hunt',                                            TRUE, NOW(), NOW()),
  ('Design Patterns',                   'Gang of Four',              250000,   4, 'Design Patterns Elements of Reusable Object-Oriented Software Erich Gamma',       TRUE, NOW(), NOW()),

  -- Triết học & Cổ điển
  ('The Art of War',                    'Tôn Tử',                     45000,  60, 'The Art of War Sun Tzu',                                                         TRUE, NOW(), NOW());
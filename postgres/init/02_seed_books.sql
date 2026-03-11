-- ══════════════════════════════════════════════
--  Seed: book_service_db
--  Drop toàn bộ data cũ, insert 24 đầu sách mới
-- ══════════════════════════════════════════════

\c book_service_db;

TRUNCATE TABLE app_book RESTART IDENTITY CASCADE;

INSERT INTO app_book (title, author, price, stock) VALUES
  -- Văn học Việt Nam
  ('Mắt Biếc',                          'Nguyễn Nhật Ánh',             72000,  30),
  ('Tôi Thấy Hoa Vàng Trên Cỏ Xanh',   'Nguyễn Nhật Ánh',             78000,  35),
  ('Cho Tôi Xin Một Vé Đi Tuổi Thơ',   'Nguyễn Nhật Ánh',             68000,  20),
  ('Số Đỏ',                             'Vũ Trọng Phụng',              55000,  14),
  ('Chí Phèo',                          'Nam Cao',                     48000,  18),

  -- Văn học nước ngoài
  ('Nhà Giả Kim',                       'Paulo Coelho',                89000,  25),
  ('Hoàng Tử Bé',                       'Antoine de Saint-Exupéry',   55000,  42),
  ('Không Gia Đình',                    'Hector Malot',                65000,  22),
  ('Cây Cam Ngọt Của Tôi',              'José Mauro de Vasconcelos',   82000,  28),
  ('Bố Già',                            'Mario Puzo',                 145000,  11),
  ('1984',                              'George Orwell',               95000,   7),
  ('The Great Gatsby',                  'F. Scott Fitzgerald',         85000,   6),
  ('Harry Potter và Hòn Đá Phù Thủy',  'J.K. Rowling',               139000,  50),
  ('Sherlock Holmes Toàn Tập',          'Arthur Conan Doyle',         199000,   9),
  ('Dune',                              'Frank Herbert',              135000,  18),

  -- Kỹ năng & Phát triển bản thân
  ('Đắc Nhân Tâm',                      'Dale Carnegie',               75000,   3),
  ('Atomic Habits',                     'James Clear',                110000,   0),
  ('Tư Duy Nhanh Và Chậm',             'Daniel Kahneman',            120000,  12),
  ('Sapiens: Lược Sử Loài Người',       'Yuval Noah Harari',          150000,   8),
  ('Đừng Bao Giờ Đi Ăn Một Mình',      'Keith Ferrazzi',              98000,  16),

  -- Lập trình & Công nghệ
  ('Clean Code',                        'Robert C. Martin',           185000,   2),
  ('The Pragmatic Programmer',          'Andrew Hunt',                200000,   5),
  ('Design Patterns',                   'Gang of Four',               250000,   4),

  -- Triết học & Cổ điển
  ('The Art of War',                    'Tôn Tử',                      45000,  60);
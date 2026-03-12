-- ══════════════════════════════════════════════
--  Seed: book_service_db
--  Drop toàn bộ data cũ, insert 24 đầu sách mới
-- ══════════════════════════════════════════════

\c book_service_db;

TRUNCATE TABLE app_book RESTART IDENTITY CASCADE;

INSERT INTO app_book (title, author, price, stock, search_name) VALUES
  -- Văn học Việt Nam
  ('Mắt Biếc',                          'Nguyễn Nhật Ánh',             72000,  30, 'Mat Biec Nguyen Nhat Anh'),
  ('Tôi Thấy Hoa Vàng Trên Cỏ Xanh',   'Nguyễn Nhật Ánh',             78000,  35, 'The Yellow Flowers on the Green Grass Nguyen Nhat Anh'),
  ('Cho Tôi Xin Một Vé Đi Tuổi Thơ',   'Nguyễn Nhật Ánh',             68000,  20, 'A Ticket to Childhood Nguyen Nhat Anh'),
  ('Số Đỏ',                             'Vũ Trọng Phụng',              55000,  14, 'Dumb Luck Vu Trong Phung'),
  ('Chí Phèo',                          'Nam Cao',                     48000,  18, 'Chi Pheo Nam Cao'),

  -- Văn học nước ngoài
  ('Nhà Giả Kim',                       'Paulo Coelho',                89000,  25, 'The Alchemist Paulo Coelho'),
  ('Hoàng Tử Bé',                       'Antoine de Saint-Exupéry',   55000,  42, 'The Little Prince Antoine de Saint-Exupery'),
  ('Không Gia Đình',                    'Hector Malot',                65000,  22, 'Nobody''s Boy Hector Malot'),
  ('Cây Cam Ngọt Của Tôi',              'José Mauro de Vasconcelos',   82000,  28, 'My Sweet Orange Tree Jose Mauro de Vasconcelos'),
  ('Bố Già',                            'Mario Puzo',                 145000,  11, 'The Godfather Mario Puzo'),
  ('1984',                              'George Orwell',               95000,   7, '1984 George Orwell'),
  ('The Great Gatsby',                  'F. Scott Fitzgerald',         85000,   6, 'The Great Gatsby F. Scott Fitzgerald'),
  ('Harry Potter và Hòn Đá Phù Thủy',  'J.K. Rowling',               139000,  50, 'Harry Potter and the Philosopher''s Stone J.K. Rowling'),
  ('Sherlock Holmes Toàn Tập',          'Arthur Conan Doyle',         199000,   9, 'The Complete Sherlock Holmes Arthur Conan Doyle'),
  ('Dune',                              'Frank Herbert',              135000,  18, 'Dune Frank Herbert'),

  -- Kỹ năng & Phát triển bản thân
  ('Đắc Nhân Tâm',                      'Dale Carnegie',               75000,   3, 'How to Win Friends and Influence People Dale Carnegie'),
  ('Atomic Habits',                     'James Clear',                110000,   0, 'Atomic Habits James Clear'),
  ('Tư Duy Nhanh Và Chậm',             'Daniel Kahneman',            120000,  12, 'Thinking Fast and Slow Daniel Kahneman'),
  ('Sapiens: Lược Sử Loài Người',       'Yuval Noah Harari',          150000,   8, 'Sapiens A Brief History of Humankind Yuval Noah Harari'),
  ('Đừng Bao Giờ Đi Ăn Một Mình',      'Keith Ferrazzi',              98000,  16, 'Never Eat Alone Keith Ferrazzi'),

  -- Lập trình & Công nghệ
  ('Clean Code',                        'Robert C. Martin',           185000,   2, 'Clean Code Robert C. Martin'),
  ('The Pragmatic Programmer',          'Andrew Hunt',                200000,   5, 'The Pragmatic Programmer Andrew Hunt'),
  ('Design Patterns',                   'Gang of Four',               250000,   4, 'Design Patterns Elements of Reusable Object-Oriented Software Erich Gamma'),

  -- Triết học & Cổ điển
  ('The Art of War',                    'Tôn Tử',                      45000,  60, 'The Art of War Sun Tzu');
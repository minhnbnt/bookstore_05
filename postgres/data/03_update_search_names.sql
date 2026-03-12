-- ══════════════════════════════════════════════
--  Update: search_name cho 24 đầu sách
--  Chạy thủ công sau khi migrate xong:
--  podman cp postgres/data/03_update_search_names.sql bookstore_05-postgres-1:/tmp/
--  podman exec bookstore_05-postgres-1 psql -U postgres -f /tmp/03_update_search_names.sql
-- ══════════════════════════════════════════════

\c book_service_db;

UPDATE app_book SET search_name = v.search_name
FROM (VALUES
  (1,  'Mat Biec Nguyen Nhat Anh'),
  (2,  'toi thay hoa vang tren co xanh'),
  (3,  'A Ticket to Childhood Nguyen Nhat Anh'),
  (4,  'Dumb Luck Vu Trong Phung'),
  (5,  'Chi Pheo Nam Cao'),
  (6,  'The Alchemist Paulo Coelho'),
  (7,  'The Little Prince Antoine de Saint-Exupery'),
  (8,  'Nobody''s Boy Hector Malot'),
  (9,  'My Sweet Orange Tree Jose Mauro de Vasconcelos'),
  (10, 'The Godfather Mario Puzo'),
  (11, '1984 George Orwell'),
  (12, 'The Great Gatsby F. Scott Fitzgerald'),
  (13, 'Harry Potter and the Philosopher''s Stone J.K. Rowling'),
  (14, 'The Complete Sherlock Holmes Arthur Conan Doyle'),
  (15, 'Dune Frank Herbert'),
  (16, 'How to Win Friends and Influence People Dale Carnegie'),
  (17, 'Atomic Habits James Clear'),
  (18, 'Thinking Fast and Slow Daniel Kahneman'),
  (19, 'Sapiens A Brief History of Humankind Yuval Noah Harari'),
  (20, 'Never Eat Alone Keith Ferrazzi'),
  (21, 'Clean Code Robert C. Martin'),
  (22, 'The Pragmatic Programmer Andrew Hunt'),
  (23, 'Design Patterns Elements of Reusable Object-Oriented Software Erich Gamma'),
  (24, 'The Art of War Sun Tzu')
) AS v(id, search_name)
WHERE app_book.id = v.id;

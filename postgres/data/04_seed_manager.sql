-- ══════════════════════════════════════════════
--  Seed: manager_service_db
--  Tạo tài khoản admin mặc định cho BookNest
--  Email: admin@booknest.vn / Password: admin123
--
--  Password hash = SHA-256('admin123')
--
--  Chạy thủ công sau khi manager-service đã migrate xong:
--    podman exec -i bookstore_05-postgres-1 psql -U postgres -d manager_service_db < postgres/data/04_seed_manager.sql
-- ══════════════════════════════════════════════

INSERT INTO app_manager (name, email, password_hash, is_superadmin, created_at)
VALUES (
    'Admin BookNest',
    'admin@booknest.vn',
    '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9',
    TRUE,
    NOW()
)
ON CONFLICT (email) DO NOTHING;
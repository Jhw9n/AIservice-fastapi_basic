-- =====================================================================
--  7.1 실습용 DB 준비 (MySQL에서 실행)
-- =====================================================================

-- 1) 실습 시작 전: 데이터베이스 생성 (SQLAlchemy는 DB는 만들어 주지 않음)
CREATE DATABASE IF NOT EXISTS fastapi_db
    DEFAULT CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE db_name;

-- 2) 실습 중 확인용
SHOW TABLES;
SHOW CREATE TABLE users;        -- 실습 01~04
SELECT * FROM users;

-- SHOW CREATE TABLE members;   -- 실습 01-2 (models_example.py)
-- SELECT * FROM members;
-- SELECT * FROM parents;

-- SHOW CREATE TABLE products;  -- 실습 05
-- SELECT * FROM products;

-- 3) 초기화가 필요할 때 (모든 실습 데이터 삭제)
-- DROP TABLE IF EXISTS members, parents, users, products;

-- 4) 실습 05 과제 4: 기존 데이터를 유지하면서 컬럼 추가
-- ALTER TABLE products ADD COLUMN stock INT DEFAULT 0;

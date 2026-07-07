-- MySQL에서 커피 챗봇 실습용 데이터베이스를 생성하는 SQL입니다.
CREATE DATABASE IF NOT EXISTS coffee_chatbot_db
DEFAULT CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

-- 생성한 데이터베이스를 사용합니다.
USE coffee_chatbot_db;

-- 테이블(users, menus, orders, order_items, payments)은
-- FastAPI 앱 실행 시 SQLAlchemy가 자동 생성합니다.
-- 기본 메뉴 데이터도 앱 시작 시 자동으로 시드(seed)됩니다.

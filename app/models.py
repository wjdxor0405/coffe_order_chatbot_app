# app/models.py
# DB 테이블과 매핑되는 SQLAlchemy ORM 모델을 정의합니다.
# 회원정보(User), 메뉴정보(Menu), 주문내역(Order/OrderItem), 결제정보(Payment)를 모두 DB에 저장합니다.

from datetime import datetime  # 생성일과 수정일의 기본값을 만들기 위해 사용합니다.
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, JSON, String, Text  # 컬럼 타입을 정의하기 위해 사용합니다.
from sqlalchemy.orm import relationship  # 테이블 간 관계를 표현하기 위해 사용합니다.
from app.database import Base  # 모든 ORM 모델이 상속받는 Base 클래스를 가져옵니다.


class User(Base):
    # users 테이블과 매핑되는 회원정보 모델입니다.
    __tablename__ = "users"  # 실제 DB 테이블 이름을 지정합니다.

    id = Column(Integer, primary_key=True, index=True)  # 회원 고유 번호이며 기본키입니다.
    username = Column(String(50), unique=True, index=True, nullable=False)  # 로그인 아이디이며 중복을 허용하지 않습니다.
    password_hash = Column(String(255), nullable=False)  # 원문이 아닌 해시된 비밀번호를 저장합니다.
    name = Column(String(50), nullable=False)  # 회원 이름을 저장합니다.
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)  # 가입 시각을 저장합니다.

    orders = relationship("Order", back_populates="user", cascade="all, delete-orphan")  # 회원이 만든 주문 목록 관계입니다.


class Menu(Base):
    # menus 테이블과 매핑되는 메뉴정보 모델입니다.
    __tablename__ = "menus"  # 실제 DB 테이블 이름을 지정합니다.

    id = Column(Integer, primary_key=True, index=True)  # 메뉴 고유 번호이며 기본키입니다.
    name = Column(String(100), nullable=False)  # 사용자에게 보여줄 메뉴 이름입니다.
    category = Column(String(50), nullable=False, default="coffee")  # 메뉴 종류를 구분하는 카테고리입니다.
    temperature = Column(JSON, nullable=False, default=list)  # 선택 가능한 온도 옵션 목록입니다. 예: ["hot", "ice"]
    taste_tags = Column(JSON, nullable=False, default=list)  # 추천에 사용할 맛 태그 목록입니다.
    description = Column(Text, nullable=False, default="")  # 메뉴 설명입니다.
    price = Column(Integer, nullable=False, default=0)  # 기본 가격입니다.
    is_active = Column(Boolean, nullable=False, default=True)  # 판매 여부입니다. False면 목록에서 숨깁니다.
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)  # 메뉴 등록 시각입니다.

    order_items = relationship("OrderItem", back_populates="menu")  # 이 메뉴가 담긴 주문 항목 관계입니다.


class Order(Base):
    # orders 테이블과 매핑되는 주문내역 모델입니다.
    # status가 "cart"이면 아직 결제 전 장바구니 상태이고, "paid"이면 결제 완료된 주문입니다.
    __tablename__ = "orders"  # 실제 DB 테이블 이름을 지정합니다.

    id = Column(Integer, primary_key=True, index=True)  # 주문 고유 번호이며 기본키입니다.
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # 주문한 회원 users.id를 참조하는 외래키입니다.
    status = Column(String(20), nullable=False, default="cart")  # 주문 상태입니다. cart / paid / canceled
    total_price = Column(Integer, nullable=False, default=0)  # 주문 총액입니다.
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)  # 주문 생성 시각입니다.
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)  # 변경 시 자동 갱신되는 시각입니다.

    user = relationship("User", back_populates="orders")  # 주문한 회원 정보를 가져오기 위한 관계입니다.
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")  # 주문에 포함된 항목 목록 관계입니다.
    payment = relationship("Payment", back_populates="order", uselist=False, cascade="all, delete-orphan")  # 주문 1건에 연결된 결제 정보입니다.


class OrderItem(Base):
    # order_items 테이블과 매핑되는 주문 항목(장바구니 항목) 모델입니다.
    __tablename__ = "order_items"  # 실제 DB 테이블 이름을 지정합니다.

    id = Column(Integer, primary_key=True, index=True)  # 항목 고유 번호이며 기본키입니다.
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)  # 소속 주문 orders.id를 참조하는 외래키입니다.
    menu_id = Column(Integer, ForeignKey("menus.id"), nullable=False)  # 담긴 메뉴 menus.id를 참조하는 외래키입니다.
    name = Column(String(100), nullable=False)  # 주문 당시의 메뉴 이름을 저장합니다.(메뉴명이 바뀌어도 기록 유지)
    temperature = Column(String(10), nullable=False, default="ice")  # 선택한 온도 옵션입니다.
    quantity = Column(Integer, nullable=False, default=1)  # 주문 수량입니다.
    price = Column(Integer, nullable=False, default=0)  # 주문 당시의 단가입니다.
    subtotal = Column(Integer, nullable=False, default=0)  # 단가 x 수량 소계입니다.
    option_note = Column(String(255), nullable=False, default="")  # 샷 추가 등 추가 옵션 메모입니다.

    order = relationship("Order", back_populates="items")  # 소속 주문 관계입니다.
    menu = relationship("Menu", back_populates="order_items")  # 원본 메뉴 관계입니다.


class Payment(Base):
    # payments 테이블과 매핑되는 결제정보 모델입니다.
    __tablename__ = "payments"  # 실제 DB 테이블 이름을 지정합니다.

    id = Column(Integer, primary_key=True, index=True)  # 결제 고유 번호이며 기본키입니다.
    order_id = Column(Integer, ForeignKey("orders.id"), unique=True, nullable=False)  # 결제 대상 주문 외래키입니다.(주문당 1건)
    amount = Column(Integer, nullable=False, default=0)  # 실제 결제 금액입니다.
    method = Column(String(20), nullable=False, default="demo")  # 결제 수단입니다. demo / card / cash 등
    status = Column(String(20), nullable=False, default="paid")  # 결제 상태입니다. paid / canceled
    paid_at = Column(DateTime, default=datetime.utcnow, nullable=False)  # 결제 완료 시각입니다.
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)  # 결제 레코드 생성 시각입니다.

    order = relationship("Order", back_populates="payment")  # 결제가 연결된 주문 관계입니다.

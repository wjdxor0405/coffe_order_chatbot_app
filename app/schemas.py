# app/schemas.py
# API 요청과 응답 데이터 구조를 정의하는 Pydantic 스키마 파일입니다.
# 기존 챗봇 스키마(ChatRequest, CartAddRequest)는 그대로 유지하고,
# 회원/메뉴/주문/결제 CRUD 스키마를 추가로 정의합니다.

from datetime import datetime  # 응답에 날짜와 시간을 포함하기 위해 사용합니다.
from typing import List, Optional  # 목록/선택 필드 타입 힌트에 사용합니다.
from pydantic import BaseModel, Field  # 데이터 검증 모델과 필드 조건을 정의하기 위해 사용합니다.


# ============================================================
# 챗봇 관련 스키마 (기존 구조 유지)
# ============================================================
class ChatRequest(BaseModel):
    # 사용자가 챗봇에 보내는 요청 데이터 구조입니다.
    message: str = Field(..., min_length=1, description="사용자 입력 메시지")  # 사용자가 입력한 자연어 메시지입니다.
    top_k: int = Field(default=3, ge=1, le=5, description="추천 메뉴 개수")  # 추천 메뉴 개수입니다.


class CartAddRequest(BaseModel):
    # 장바구니에 담을 때 사용하는 요청 데이터 구조입니다.
    menu_id: int = Field(..., description="메뉴 ID")  # 메뉴 고유 번호입니다.
    temperature: str = Field(default="ice", description="온도 옵션")  # hot 또는 ice 온도 옵션입니다.
    quantity: int = Field(default=1, ge=1, le=20, description="수량")  # 주문 수량입니다.
    option_note: str = Field(default="", description="추가 옵션")  # 샷 추가, 시럽 추가 등 요청사항입니다.


# ============================================================
# 회원(User) 관련 스키마
# ============================================================
class UserCreate(BaseModel):
    # 회원가입 요청 데이터 구조입니다.
    username: str = Field(..., min_length=3, max_length=50, description="로그인 아이디")  # 아이디 길이를 검증합니다.
    password: str = Field(..., min_length=4, max_length=100, description="로그인 비밀번호")  # 비밀번호 길이를 검증합니다.
    name: str = Field(..., min_length=1, max_length=50, description="회원 이름")  # 이름 길이를 검증합니다.


class UserResponse(BaseModel):
    # 회원 정보 응답 구조입니다.
    id: int  # 회원 고유 번호입니다.
    username: str  # 로그인 아이디입니다.
    name: str  # 회원 이름입니다.
    created_at: datetime  # 가입 시각입니다.

    model_config = {"from_attributes": True}  # SQLAlchemy ORM 객체를 응답으로 변환할 수 있게 합니다.


class TokenResponse(BaseModel):
    # 로그인 성공 후 반환할 JWT 토큰 응답 구조입니다.
    access_token: str  # API 인증에 사용할 액세스 토큰입니다.
    token_type: str = "bearer"  # Swagger 인증 방식에서 사용하는 토큰 타입입니다.


# ============================================================
# 메뉴(Menu) 관련 스키마
# ============================================================
class MenuBase(BaseModel):
    # 메뉴 생성/수정 시 공통으로 사용하는 필드입니다.
    name: str = Field(..., min_length=1, max_length=100, description="메뉴 이름")  # 메뉴 이름입니다.
    category: str = Field(default="coffee", max_length=50, description="메뉴 카테고리")  # 메뉴 카테고리입니다.
    temperature: List[str] = Field(default_factory=list, description="온도 옵션 목록")  # 온도 옵션 목록입니다.
    taste_tags: List[str] = Field(default_factory=list, description="맛 태그 목록")  # 맛 태그 목록입니다.
    description: str = Field(default="", description="메뉴 설명")  # 메뉴 설명입니다.
    price: int = Field(..., ge=0, description="가격")  # 메뉴 가격입니다.


class MenuCreate(MenuBase):
    # 메뉴 등록 요청 구조입니다.(공통 필드를 그대로 사용)
    pass


class MenuUpdate(BaseModel):
    # 메뉴 수정 요청 구조입니다. 전달된 필드만 부분 수정합니다.
    name: Optional[str] = Field(default=None, min_length=1, max_length=100, description="메뉴 이름")  # 수정할 이름입니다.
    category: Optional[str] = Field(default=None, max_length=50, description="메뉴 카테고리")  # 수정할 카테고리입니다.
    temperature: Optional[List[str]] = Field(default=None, description="온도 옵션 목록")  # 수정할 온도 옵션입니다.
    taste_tags: Optional[List[str]] = Field(default=None, description="맛 태그 목록")  # 수정할 맛 태그입니다.
    description: Optional[str] = Field(default=None, description="메뉴 설명")  # 수정할 설명입니다.
    price: Optional[int] = Field(default=None, ge=0, description="가격")  # 수정할 가격입니다.
    is_active: Optional[bool] = Field(default=None, description="판매 여부")  # 판매 여부입니다.


class MenuResponse(MenuBase):
    # 메뉴 응답 구조입니다.
    id: int  # 메뉴 고유 번호입니다.
    is_active: bool  # 판매 여부입니다.
    created_at: datetime  # 등록 시각입니다.

    model_config = {"from_attributes": True}  # ORM 객체 기반 변환을 허용합니다.


# ============================================================
# 주문(Order) 관련 스키마
# ============================================================
class OrderItemResponse(BaseModel):
    # 주문 항목(장바구니 항목) 응답 구조입니다.
    id: int  # 항목 고유 번호입니다.
    menu_id: int  # 메뉴 번호입니다.
    name: str  # 메뉴 이름입니다.
    temperature: str  # 온도 옵션입니다.
    quantity: int  # 수량입니다.
    price: int  # 단가입니다.
    subtotal: int  # 소계입니다.
    option_note: str  # 추가 옵션 메모입니다.

    model_config = {"from_attributes": True}  # ORM 객체 기반 변환을 허용합니다.


class OrderResponse(BaseModel):
    # 주문 상세 응답 구조입니다.
    id: int  # 주문 고유 번호입니다.
    user_id: int  # 주문한 회원 번호입니다.
    status: str  # 주문 상태입니다.(cart/paid/canceled)
    total_price: int  # 주문 총액입니다.
    created_at: datetime  # 주문 생성 시각입니다.
    updated_at: datetime  # 마지막 변경 시각입니다.
    items: List[OrderItemResponse] = Field(default_factory=list)  # 주문에 포함된 항목 목록입니다.

    model_config = {"from_attributes": True}  # ORM 객체 기반 변환을 허용합니다.


class OrderListResponse(BaseModel):
    # 주문 내역 목록에서 사용할 간단 응답 구조입니다.
    id: int  # 주문 번호입니다.
    status: str  # 주문 상태입니다.
    total_price: int  # 주문 총액입니다.
    item_count: int  # 담긴 항목 수입니다.
    created_at: datetime  # 주문 생성 시각입니다.

    model_config = {"from_attributes": True}  # ORM 객체 기반 변환을 허용합니다.


# ============================================================
# 결제(Payment) 관련 스키마
# ============================================================
class PaymentCreate(BaseModel):
    # 결제 요청 구조입니다.
    method: str = Field(default="demo", max_length=20, description="결제 수단(demo/card/cash)")  # 결제 수단입니다.


class PaymentResponse(BaseModel):
    # 결제 정보 응답 구조입니다.
    id: int  # 결제 고유 번호입니다.
    order_id: int  # 결제된 주문 번호입니다.
    amount: int  # 결제 금액입니다.
    method: str  # 결제 수단입니다.
    status: str  # 결제 상태입니다.
    paid_at: datetime  # 결제 완료 시각입니다.

    model_config = {"from_attributes": True}  # ORM 객체 기반 변환을 허용합니다.


class CheckoutResponse(BaseModel):
    # 결제 완료 후 주문과 결제 정보를 함께 돌려주는 응답 구조입니다.
    ok: bool  # 처리 성공 여부입니다.
    message: str  # 안내 메시지입니다.
    order: Optional[OrderResponse] = None  # 결제된 주문 정보입니다.
    payment: Optional[PaymentResponse] = None  # 생성된 결제 정보입니다.

# app/routers/order.py
# 장바구니, 결제(체크아웃), 주문내역 조회 API를 정의하는 라우터 파일입니다.
# 모든 엔드포인트는 로그인한 회원만 사용할 수 있습니다.(주문/결제는 회원별로 관리)

from typing import List  # 목록 응답 타입 힌트에 사용합니다.
from fastapi import APIRouter, Depends, HTTPException, status  # 라우터, 의존성 주입, 오류 응답에 사용합니다.
from sqlalchemy.orm import Session  # DB 세션 타입 힌트에 사용합니다.
from app.database import get_db  # DB 세션을 주입받기 위해 사용합니다.
from app.models import Order, User  # 주문 ORM 모델과 로그인 사용자 타입입니다.
from app.schemas import (  # 요청/응답 스키마를 가져옵니다.
    CartAddRequest,
    CheckoutResponse,
    OrderListResponse,
    OrderResponse,
    PaymentCreate,
    PaymentResponse,
)
from app.security import get_current_user  # 로그인 사용자 확인 의존성 함수입니다.
from app.services import order_service, payment_service  # 주문/결제 DB 서비스 계층입니다.

router = APIRouter(prefix="/api/orders", tags=["장바구니/주문/결제"])  # /api/orders로 시작하는 주문 API 그룹입니다.


def to_order_list_response(order: Order) -> OrderListResponse:
    # Order ORM 객체를 주문 목록 응답 구조로 변환하는 보조 함수입니다.
    return OrderListResponse(  # 목록 응답 객체를 생성합니다.
        id=order.id,  # 주문 번호입니다.
        status=order.status,  # 주문 상태입니다.
        total_price=order.total_price,  # 주문 총액입니다.
        item_count=len(order.items),  # 담긴 항목 수입니다.
        created_at=order.created_at,  # 주문 생성 시각입니다.
    )


# ---------------- 장바구니 ----------------
@router.get("/cart", response_model=OrderResponse)
def get_cart(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # 현재 회원의 장바구니를 조회하는 API입니다.
    return order_service.get_cart(db, current_user)  # 회원의 장바구니 주문을 반환합니다.


@router.post("/cart/add", response_model=OrderResponse)
def add_to_cart(
    request_data: CartAddRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    # 추천 카드에서 선택한 메뉴를 장바구니에 담는 API입니다.
    cart = order_service.add_item_to_cart(  # 서비스 계층을 통해 장바구니에 항목을 추가합니다.
        db,
        current_user,
        request_data.menu_id,
        request_data.temperature,
        request_data.quantity,
        request_data.option_note,
    )
    if cart is None:  # 메뉴를 찾지 못하면 400 오류를 반환합니다.
        raise HTTPException(status_code=400, detail="해당 메뉴를 찾을 수 없습니다.")  # 잘못된 메뉴 오류입니다.
    return cart  # 갱신된 장바구니 주문을 반환합니다.


@router.post("/cart/clear", response_model=OrderResponse)
def clear_cart(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # 현재 회원의 장바구니를 비우는 API입니다.
    return order_service.clear_cart(db, current_user)  # 비워진 장바구니 주문을 반환합니다.


# ---------------- 결제(체크아웃) ----------------
@router.post("/checkout", response_model=CheckoutResponse)
def checkout(
    payment_data: PaymentCreate = PaymentCreate(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 장바구니를 결제 처리하고 주문내역과 결제정보를 DB에 저장하는 API입니다.
    ok, message, order, payment = payment_service.checkout(db, current_user, method=payment_data.method)  # 결제를 수행합니다.
    if not ok:  # 결제 실패(장바구니 비어 있음 등) 시 안내만 반환합니다.
        return CheckoutResponse(ok=False, message=message)  # 실패 응답을 반환합니다.
    return CheckoutResponse(  # 성공 응답을 구성합니다.
        ok=True,
        message=message,  # "결제가 완료되었습니다." 메시지입니다.
        order=OrderResponse.model_validate(order),  # 결제된 주문 정보입니다.
        payment=PaymentResponse.model_validate(payment),  # 생성된 결제 정보입니다.
    )


# ---------------- 주문내역 ----------------
@router.get("", response_model=List[OrderListResponse])
def get_orders(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # 현재 회원의 주문내역(결제 완료된 주문)을 최신순으로 조회하는 API입니다.
    orders = order_service.list_orders(db, current_user, include_cart=False)  # 장바구니를 제외한 주문을 조회합니다.
    return [to_order_list_response(order) for order in orders]  # 목록 응답 구조로 변환하여 반환합니다.


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(order_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # 특정 주문의 상세 내역을 조회하는 API입니다.
    order = order_service.get_order(db, current_user, order_id)  # 본인 주문을 조회합니다.
    if not order:  # 주문이 없거나 본인 것이 아니면 404 오류를 반환합니다.
        raise HTTPException(status_code=404, detail="주문을 찾을 수 없습니다.")  # 존재하지 않는 주문 오류입니다.
    return order  # 주문 상세를 반환합니다.


@router.get("/{order_id}/payment", response_model=PaymentResponse)
def get_order_payment(order_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # 특정 주문의 결제정보를 조회하는 API입니다.
    order = order_service.get_order(db, current_user, order_id)  # 본인 주문인지 확인합니다.
    if not order:  # 주문이 없으면 404 오류를 반환합니다.
        raise HTTPException(status_code=404, detail="주문을 찾을 수 없습니다.")  # 존재하지 않는 주문 오류입니다.
    payment = payment_service.get_payment_by_order(db, order_id)  # 결제 정보를 조회합니다.
    if not payment:  # 결제 정보가 없으면 404 오류를 반환합니다.
        raise HTTPException(status_code=404, detail="결제 정보가 없습니다.")  # 미결제 주문 오류입니다.
    return payment  # 결제 정보를 반환합니다.

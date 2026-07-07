# app/services/payment_service.py
# 결제(Payment) 관련 DB 작업을 담당하는 서비스 계층입니다.
# 결제 처리 시 장바구니 주문을 결제 완료 상태로 바꾸고 결제 레코드를 생성합니다.

from typing import Optional, Tuple  # 선택/튜플 반환 타입 힌트에 사용합니다.
from sqlalchemy.orm import Session  # DB 세션 타입 힌트에 사용합니다.
from app.models import Order, Payment, User  # 주문/결제 ORM 모델입니다.
from app.services import order_service  # 장바구니 조회를 위해 주문 서비스를 재사용합니다.


def checkout(db: Session, user: User, method: str = "demo") -> Tuple[bool, str, Optional[Order], Optional[Payment]]:
    # 회원의 장바구니를 결제 처리합니다.
    # 반환: (성공여부, 메시지, 주문객체, 결제객체)
    cart = order_service.get_or_create_cart(db, user)  # 회원의 장바구니 주문을 확보합니다.
    if not cart.items:  # 장바구니가 비어 있으면 결제할 수 없습니다.
        return False, "장바구니가 비어 있습니다.", None, None  # 실패 결과를 반환합니다.

    cart.status = "paid"  # 장바구니 주문을 결제 완료 상태로 변경합니다.(이제 주문내역이 됩니다)
    payment = Payment(  # 결제 레코드를 생성합니다.
        order_id=cart.id,  # 결제 대상 주문 번호입니다.
        amount=cart.total_price,  # 결제 금액은 주문 총액과 같습니다.
        method=method,  # 결제 수단입니다.
        status="paid",  # 결제 상태를 완료로 설정합니다.
    )
    db.add(payment)  # 결제 레코드를 세션에 추가합니다.
    db.commit()  # 주문 상태 변경과 결제 INSERT를 함께 DB에 반영합니다.
    db.refresh(cart)  # 변경된 주문을 새로고침합니다.
    db.refresh(payment)  # 생성된 결제 정보를 새로고침합니다.
    return True, "결제가 완료되었습니다.", cart, payment  # 성공 결과를 반환합니다.


def get_payment_by_order(db: Session, order_id: int) -> Optional[Payment]:
    # 특정 주문의 결제 정보를 조회합니다. 없으면 None을 반환합니다.
    return db.query(Payment).filter(Payment.order_id == order_id).first()  # 주문 번호로 결제를 조회합니다.

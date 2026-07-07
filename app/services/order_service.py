# app/services/order_service.py
# 주문(Order)과 장바구니 항목(OrderItem) 관련 DB 작업을 담당하는 서비스 계층입니다.
# 장바구니는 status="cart" 인 임시 주문으로 DB에 저장되며,
# 결제가 완료되면 status="paid" 로 바뀌어 그대로 주문내역이 됩니다.

from typing import List, Optional  # 목록/선택 타입 힌트에 사용합니다.
from sqlalchemy.orm import Session  # DB 세션 타입 힌트에 사용합니다.
from app.models import Menu, Order, OrderItem, User  # 주문 관련 ORM 모델입니다.
from app.services import menu_service  # 메뉴 조회를 위해 메뉴 서비스를 재사용합니다.


def get_or_create_cart(db: Session, user: User) -> Order:
    # 회원의 결제 전 장바구니(status="cart") 주문을 가져오고, 없으면 새로 만듭니다.
    cart = (  # 현재 회원의 장바구니 주문을 조회합니다.
        db.query(Order)
        .filter(Order.user_id == user.id, Order.status == "cart")
        .order_by(Order.id.desc())
        .first()
    )
    if cart:  # 이미 장바구니가 있으면 그대로 사용합니다.
        return cart  # 기존 장바구니 주문을 반환합니다.
    cart = Order(user_id=user.id, status="cart", total_price=0)  # 새 장바구니 주문 객체를 만듭니다.
    db.add(cart)  # 세션에 추가합니다.
    db.commit()  # INSERT를 DB에 반영합니다.
    db.refresh(cart)  # 생성된 id 등을 객체에 반영합니다.
    return cart  # 새로 만든 장바구니 주문을 반환합니다.


def _recalculate_total(db: Session, order: Order) -> None:
    # 주문에 담긴 모든 항목의 소계를 합산하여 총액을 다시 계산합니다.
    order.total_price = sum(item.subtotal for item in order.items)  # 항목 소계의 합으로 총액을 갱신합니다.
    db.commit()  # 변경된 총액을 DB에 반영합니다.
    db.refresh(order)  # 최신 값을 객체에 반영합니다.


def add_item_to_cart(
    db: Session, user: User, menu_id: int, temperature: str, quantity: int, option_note: str = ""
) -> Optional[Order]:
    # 회원의 장바구니에 메뉴를 담습니다. 메뉴가 없으면 None을 반환합니다.
    menu: Optional[Menu] = menu_service.get_menu(db, menu_id)  # 담을 메뉴를 조회합니다.
    if not menu or not menu.is_active:  # 메뉴가 없거나 판매 중이 아니면 담을 수 없습니다.
        return None  # 실패를 의미하는 None을 반환합니다.
    if temperature not in (menu.temperature or []):  # 선택한 온도가 옵션에 없으면 첫 번째 온도로 보정합니다.
        temperature = (menu.temperature or ["ice"])[0]  # 사용 가능한 첫 온도 옵션으로 변경합니다.

    cart = get_or_create_cart(db, user)  # 회원의 장바구니 주문을 확보합니다.
    item = OrderItem(  # 담을 주문 항목 객체를 만듭니다.
        order_id=cart.id,  # 소속 장바구니 주문 번호입니다.
        menu_id=menu.id,  # 메뉴 번호입니다.
        name=menu.name,  # 주문 당시 메뉴 이름을 저장합니다.
        temperature=temperature,  # 선택한 온도입니다.
        quantity=quantity,  # 수량입니다.
        price=menu.price,  # 주문 당시 단가입니다.
        subtotal=menu.price * quantity,  # 소계(단가 x 수량)입니다.
        option_note=option_note,  # 추가 옵션 메모입니다.
    )
    db.add(item)  # 항목을 세션에 추가합니다.
    db.commit()  # INSERT를 DB에 반영합니다.
    db.refresh(cart)  # 장바구니 주문에 새 항목이 반영되도록 새로고침합니다.
    _recalculate_total(db, cart)  # 장바구니 총액을 다시 계산합니다.
    return cart  # 갱신된 장바구니 주문을 반환합니다.


def get_cart(db: Session, user: User) -> Order:
    # 회원의 현재 장바구니 주문을 반환합니다.(없으면 새로 생성)
    return get_or_create_cart(db, user)  # 장바구니 주문을 확보하여 반환합니다.


def clear_cart(db: Session, user: User) -> Order:
    # 회원의 장바구니 항목을 모두 비웁니다.
    cart = get_or_create_cart(db, user)  # 장바구니 주문을 확보합니다.
    for item in list(cart.items):  # 담긴 항목을 순회하며 삭제합니다.(list로 복사 후 순회)
        db.delete(item)  # 각 항목 삭제를 준비합니다.
    db.commit()  # DELETE를 DB에 반영합니다.
    db.refresh(cart)  # 비워진 상태를 객체에 반영합니다.
    _recalculate_total(db, cart)  # 총액을 0으로 다시 계산합니다.
    return cart  # 비워진 장바구니를 반환합니다.


def list_orders(db: Session, user: User, include_cart: bool = False) -> List[Order]:
    # 회원의 주문 내역을 최신순으로 조회합니다.
    # include_cart=False면 결제 전 장바구니는 제외하고 실제 주문만 보여줍니다.
    query = db.query(Order).filter(Order.user_id == user.id)  # 회원의 주문만 조회합니다.
    if not include_cart:  # 장바구니를 제외해야 하면 필터를 추가합니다.
        query = query.filter(Order.status != "cart")  # 장바구니 상태를 제외합니다.
    return query.order_by(Order.id.desc()).all()  # 최신순으로 정렬하여 반환합니다.


def get_order(db: Session, user: User, order_id: int) -> Optional[Order]:
    # 회원 본인의 특정 주문을 조회합니다. 없거나 본인 것이 아니면 None을 반환합니다.
    return (  # 주문 번호와 회원 번호가 모두 일치하는 주문을 조회합니다.
        db.query(Order)
        .filter(Order.id == order_id, Order.user_id == user.id)
        .first()
    )

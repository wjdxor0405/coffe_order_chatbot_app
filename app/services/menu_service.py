# app/services/menu_service.py
# 메뉴(Menu) 관련 DB 작업을 담당하는 서비스 계층입니다.
# CRUD와 함께, 기존 하드코딩 메뉴(menu_data.py)를 DB에 넣는 시드(seed) 기능을 제공합니다.

from typing import List, Optional  # 목록/선택 타입 힌트에 사용합니다.
from sqlalchemy.orm import Session  # DB 세션 타입 힌트에 사용합니다.
from app.models import Menu  # 메뉴 ORM 모델입니다.
from app.schemas import MenuCreate, MenuUpdate  # 메뉴 요청 스키마입니다.
from app.menu_data import COFFEE_MENU  # 초기 시드로 사용할 기본 메뉴 데이터입니다.


def list_menus(db: Session, only_active: bool = True) -> List[Menu]:
    # 메뉴 전체 목록을 조회합니다. only_active=True면 판매 중인 메뉴만 반환합니다.
    query = db.query(Menu)  # 메뉴 조회 쿼리를 시작합니다.
    if only_active:  # 판매 중인 메뉴만 필요하면 필터를 추가합니다.
        query = query.filter(Menu.is_active == True)  # noqa: E712  # 판매 중인 메뉴만 남깁니다.
    return query.order_by(Menu.id.asc()).all()  # id 오름차순으로 전체 메뉴를 반환합니다.


def get_menu(db: Session, menu_id: int) -> Optional[Menu]:
    # 메뉴 번호로 단일 메뉴를 조회합니다. 없으면 None을 반환합니다.
    return db.query(Menu).filter(Menu.id == menu_id).first()  # id가 일치하는 첫 메뉴를 반환합니다.


def create_menu(db: Session, menu_data: MenuCreate) -> Menu:
    # 새 메뉴를 DB에 등록합니다.
    new_menu = Menu(  # 저장할 메뉴 ORM 객체를 만듭니다.
        name=menu_data.name,  # 메뉴 이름을 저장합니다.
        category=menu_data.category,  # 카테고리를 저장합니다.
        temperature=menu_data.temperature,  # 온도 옵션 목록을 저장합니다.
        taste_tags=menu_data.taste_tags,  # 맛 태그 목록을 저장합니다.
        description=menu_data.description,  # 설명을 저장합니다.
        price=menu_data.price,  # 가격을 저장합니다.
    )
    db.add(new_menu)  # 새 메뉴를 세션에 추가합니다.
    db.commit()  # INSERT를 DB에 반영합니다.
    db.refresh(new_menu)  # 생성된 id, created_at 값을 객체에 반영합니다.
    return new_menu  # 생성된 메뉴를 반환합니다.


def update_menu(db: Session, menu_id: int, menu_data: MenuUpdate) -> Optional[Menu]:
    # 메뉴를 부분 수정합니다. 대상이 없으면 None을 반환합니다.
    menu = get_menu(db, menu_id)  # 수정할 메뉴를 조회합니다.
    if not menu:  # 메뉴가 없으면 수정할 수 없습니다.
        return None  # None을 반환합니다.
    update_fields = menu_data.model_dump(exclude_unset=True)  # 요청에 실제로 담긴 필드만 추출합니다.
    for field, value in update_fields.items():  # 전달된 필드를 순회합니다.
        setattr(menu, field, value)  # 해당 필드 값을 새 값으로 변경합니다.
    db.commit()  # UPDATE를 DB에 반영합니다.
    db.refresh(menu)  # 변경된 값을 객체에 다시 반영합니다.
    return menu  # 수정된 메뉴를 반환합니다.


def delete_menu(db: Session, menu_id: int) -> bool:
    # 메뉴를 삭제합니다. 성공하면 True, 대상이 없으면 False를 반환합니다.
    menu = get_menu(db, menu_id)  # 삭제할 메뉴를 조회합니다.
    if not menu:  # 메뉴가 없으면 삭제할 수 없습니다.
        return False  # 실패를 의미하는 False를 반환합니다.
    db.delete(menu)  # 삭제 SQL을 준비합니다.
    db.commit()  # DELETE를 DB에 반영합니다.
    return True  # 성공을 의미하는 True를 반환합니다.


def seed_menus(db: Session) -> int:
    # 메뉴 테이블이 비어 있으면 기본 메뉴(menu_data.py)를 DB에 넣습니다.
    # 앱 시작 시 한 번 호출하여 초기 메뉴를 준비합니다. 삽입한 개수를 반환합니다.
    if db.query(Menu).count() > 0:  # 이미 메뉴가 있으면 중복 삽입을 막습니다.
        return 0  # 삽입하지 않았으므로 0을 반환합니다.
    inserted = 0  # 삽입한 메뉴 수를 셀 변수입니다.
    for item in COFFEE_MENU:  # 기본 메뉴 목록을 순회합니다.
        db.add(  # 각 기본 메뉴를 Menu ORM 객체로 만들어 세션에 추가합니다.
            Menu(
                name=item["name"],  # 메뉴 이름입니다.
                category=item["category"],  # 카테고리입니다.
                temperature=item["temperature"],  # 온도 옵션 목록입니다.
                taste_tags=item["taste_tags"],  # 맛 태그 목록입니다.
                description=item["description"],  # 설명입니다.
                price=item["price"],  # 가격입니다.
            )
        )
        inserted += 1  # 삽입 개수를 1 증가시킵니다.
    db.commit()  # 모든 기본 메뉴 INSERT를 DB에 반영합니다.
    return inserted  # 삽입한 메뉴 수를 반환합니다.


def search_menus(db: Session, message: str, top_k: int = 3) -> List[Menu]:
    # 사용자의 자연어 메시지에서 메뉴 이름/맛 태그를 기준으로 메뉴를 검색합니다.
    # 기존 order_service.find_menus 로직을 DB 조회 기반으로 옮긴 버전입니다.
    menus = list_menus(db, only_active=True)  # 판매 중인 전체 메뉴를 가져옵니다.
    normalized = message.lower().replace(" ", "")  # 비교를 위해 소문자화하고 공백을 제거합니다.
    scored = []  # (점수, 메뉴)를 저장할 리스트입니다.
    for menu in menus:  # 모든 메뉴를 순회하며 점수를 매깁니다.
        score = 0  # 메뉴별 점수를 0에서 시작합니다.
        if menu.name.lower().replace(" ", "") in normalized:  # 메뉴 이름이 메시지에 들어 있으면 높은 점수를 줍니다.
            score += 5  # 이름 일치 점수입니다.
        for tag in (menu.taste_tags or []):  # 메뉴의 맛 태그를 순회합니다.
            if tag in message:  # 맛 태그가 메시지에 있으면 점수를 더합니다.
                score += 2  # 맛 태그 일치 점수입니다.
        if "커피" in message and menu.category == "coffee":  # '커피' 언급 + 커피 카테고리면 약간의 점수를 줍니다.
            score += 1  # 카테고리 보정 점수입니다.
        if score > 0:  # 점수가 있는 메뉴만 후보에 담습니다.
            scored.append((score, menu))  # 점수와 메뉴를 함께 저장합니다.
    if not scored:  # 일치하는 메뉴가 없으면 기본 추천으로 앞쪽 메뉴를 사용합니다.
        return menus[:top_k]  # 앞에서 top_k개를 그대로 반환합니다.
    scored.sort(key=lambda pair: pair[0], reverse=True)  # 점수가 높은 순으로 정렬합니다.
    return [menu for _, menu in scored[:top_k]]  # 상위 top_k개의 메뉴만 반환합니다.

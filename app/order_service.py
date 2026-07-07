# app/order_service.py
# 주문 관련 "자연어 처리(NLP) 헬퍼"를 담당하는 모듈입니다.
# 기존에는 여기서 메모리 장바구니(CART)도 관리했지만,
# 이제 장바구니/주문/결제 저장은 DB 서비스 계층(app/services/)이 담당합니다.
# 이 파일에는 사용자 문장에서 온도/수량을 추출하고 메뉴를 검색하는 기능만 남깁니다.

from typing import List  # 목록 타입 힌트에 사용합니다.
from sqlalchemy.orm import Session  # DB 세션 타입 힌트에 사용합니다.
from app.models import Menu  # 메뉴 ORM 모델입니다.
from app.services import menu_service  # 메뉴 검색을 DB 기반으로 수행하기 위해 사용합니다.


def extract_temperature(message: str) -> str:
    # 사용자의 메시지에서 온도 옵션(hot/ice)을 추출하는 함수입니다.
    if any(word in message.lower() for word in ["아이스", "ice", "차가운", "시원한"]):  # 차가운 음료 표현이 있으면
        return "ice"  # ice를 반환합니다.
    if any(word in message.lower() for word in ["핫", "hot", "따뜻한", "뜨거운"]):  # 따뜻한 음료 표현이 있으면
        return "hot"  # hot을 반환합니다.
    return "ice"  # 별도 표현이 없으면 기본값 ice를 반환합니다.


def extract_quantity(message: str) -> int:
    # 사용자의 메시지에서 수량을 추출하는 함수입니다.
    korean_numbers = {"한": 1, "두": 2, "세": 3, "네": 4, "다섯": 5}  # 한국어 수량 표현을 숫자로 매핑합니다.
    for word, number in korean_numbers.items():  # 한국어 수량 표현을 순회합니다.
        if f"{word} 잔" in message or f"{word}잔" in message or f"{word} 개" in message or f"{word}개" in message:
            return number  # 해당 표현이 있으면 숫자를 반환합니다.
    for number in range(1, 10):  # 아라비아 숫자 수량(1~9)을 순회합니다.
        if f"{number}잔" in message or f"{number} 잔" in message or f"{number}개" in message or f"{number} 개" in message:
            return number  # 해당 숫자 표현이 있으면 그 숫자를 반환합니다.
    return 1  # 수량 표현이 없으면 기본값 1을 반환합니다.


def find_menus(db: Session, message: str, top_k: int = 3) -> List[Menu]:
    # 사용자 메시지에 맞는 메뉴를 DB에서 검색합니다.
    # 실제 검색 로직은 menu_service.search_menus에 위임합니다.
    return menu_service.search_menus(db, message, top_k=top_k)  # DB 기반 메뉴 검색 결과를 반환합니다.

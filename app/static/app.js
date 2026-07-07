// ==============================================================
// DOM 요소 가져오기
// ==============================================================
const chatWindow = document.getElementById("chatWindow");        // 채팅창 영역입니다.
const chatForm = document.getElementById("chatForm");            // 채팅 입력 폼입니다.
const messageInput = document.getElementById("messageInput");    // 사용자 메시지 입력창입니다.
const topKSelect = document.getElementById("topK");              // 추천 개수 선택상자입니다.
const submitButton = document.getElementById("submitButton");    // 전송 버튼입니다.
const serverStatus = document.getElementById("serverStatus");    // 서버 상태 표시 요소입니다.
const intentText = document.getElementById("intentText");        // 예측 의도 표시 요소입니다.
const confidenceText = document.getElementById("confidenceText");// 신뢰도 텍스트 요소입니다.
const confidenceBar = document.getElementById("confidenceBar");  // 신뢰도 막대 요소입니다.
const recommendList = document.getElementById("recommendList");  // 추천 목록 영역입니다.
const cartList = document.getElementById("cartList");            // 장바구니 목록 영역입니다.
const totalPrice = document.getElementById("totalPrice");        // 총액 표시 요소입니다.
const clearCartButton = document.getElementById("clearCartButton"); // 장바구니 비우기 버튼입니다.
const checkoutButton = document.getElementById("checkoutButton");   // 결제 버튼입니다.

// 인증 관련 요소입니다.
const authForms = document.getElementById("authForms");          // 로그인/회원가입 폼 묶음입니다.
const loginForm = document.getElementById("loginForm");          // 로그인 폼입니다.
const signupForm = document.getElementById("signupForm");        // 회원가입 폼입니다.
const authMessage = document.getElementById("authMessage");      // 인증 안내 메시지 영역입니다.
const userInfo = document.getElementById("userInfo");            // 로그인 후 정보 영역입니다.
const welcomeText = document.getElementById("welcomeText");      // 환영 문구 요소입니다.
const logoutButton = document.getElementById("logoutButton");    // 로그아웃 버튼입니다.
const orderList = document.getElementById("orderList");          // 주문내역 목록 영역입니다.
const refreshOrdersButton = document.getElementById("refreshOrdersButton"); // 주문내역 새로고침 버튼입니다.

// JWT 토큰을 저장하는 키 이름입니다.
const TOKEN_KEY = "coffee_access_token";

// ==============================================================
// 공통 유틸
// ==============================================================
// 저장된 토큰을 반환합니다.
function getToken() {
    return localStorage.getItem(TOKEN_KEY);
}

// 토큰을 저장합니다.
function setToken(token) {
    localStorage.setItem(TOKEN_KEY, token);
}

// 토큰을 삭제합니다.(로그아웃)
function clearToken() {
    localStorage.removeItem(TOKEN_KEY);
}

// 로그인 여부를 반환합니다.
function isLoggedIn() {
    return Boolean(getToken());
}

// 인증 헤더를 만듭니다.(로그인 상태면 Authorization 추가)
function authHeaders(extra = {}) {
    const headers = { ...extra };
    const token = getToken();
    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }
    return headers;
}

// 금액 숫자를 원화 문자열로 변환합니다.
function formatWon(value) {
    return new Intl.NumberFormat("ko-KR").format(value || 0) + "원";
}

// 날짜 문자열을 보기 좋게 변환합니다.
function formatDate(value) {
    try {
        return new Date(value).toLocaleString("ko-KR");
    } catch (e) {
        return value;
    }
}

// ==============================================================
// 채팅 UI
// ==============================================================
// 채팅창에 메시지를 추가합니다.
function appendMessage(role, text) {
    const messageDiv = document.createElement("div");
    messageDiv.className = `message ${role}`;
    if (role === "bot") {
        const avatar = document.createElement("div");
        avatar.className = "avatar";
        avatar.textContent = "🤖";
        messageDiv.appendChild(avatar);
    }
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;
    messageDiv.appendChild(bubble);
    if (role === "user") {
        const avatar = document.createElement("div");
        avatar.className = "avatar";
        avatar.textContent = "👤";
        messageDiv.appendChild(avatar);
    }
    chatWindow.appendChild(messageDiv);
    chatWindow.scrollTop = chatWindow.scrollHeight;
}

// 분석 결과 UI를 업데이트합니다.
function updateAnalysis(intent, confidence) {
    intentText.textContent = intent;
    const percent = Math.round((confidence || 0) * 100);
    confidenceText.textContent = `${percent}%`;
    confidenceBar.style.width = `${percent}%`;
}

// 추천 메뉴 목록을 화면에 그립니다.
function renderRecommendations(items, temperature, quantity) {
    recommendList.innerHTML = "";
    if (!items || items.length === 0) {
        recommendList.textContent = "추천 메뉴가 없습니다.";
        return;
    }
    items.forEach((item) => {
        const card = document.createElement("article");
        card.className = "menu-card";
        const titleRow = document.createElement("div");
        titleRow.className = "menu-card-title";
        const name = document.createElement("span");
        name.textContent = item.name;
        const price = document.createElement("span");
        price.textContent = formatWon(item.price);
        titleRow.appendChild(name);
        titleRow.appendChild(price);
        const desc = document.createElement("p");
        desc.className = "menu-desc";
        desc.textContent = item.description;
        const tagRow = document.createElement("div");
        tagRow.className = "tag-row";
        (item.taste_tags || []).forEach((tag) => {
            const tagSpan = document.createElement("span");
            tagSpan.className = "tag";
            tagSpan.textContent = tag;
            tagRow.appendChild(tagSpan);
        });
        const addButton = document.createElement("button");
        addButton.className = "add-button";
        addButton.type = "button";
        addButton.textContent = `${(temperature || "ice").toUpperCase()} ${quantity || 1}개 담기`;
        addButton.addEventListener("click", () => addToCart(item.id, temperature || "ice", quantity || 1));
        card.appendChild(titleRow);
        card.appendChild(desc);
        card.appendChild(tagRow);
        card.appendChild(addButton);
        recommendList.appendChild(card);
    });
}

// 장바구니를 화면에 그립니다.
function renderCart(cart, total) {
    cartList.innerHTML = "";
    if (!cart || cart.length === 0) {
        cartList.textContent = "담긴 메뉴가 없습니다.";
    } else {
        cart.forEach((item) => {
            const row = document.createElement("div");
            row.className = "cart-item";
            row.textContent = `${item.name} / ${item.temperature.toUpperCase()} / ${item.quantity}개 / ${formatWon(item.subtotal)}`;
            cartList.appendChild(row);
        });
    }
    totalPrice.textContent = formatWon(total || 0);
}

// ==============================================================
// 장바구니 / 결제 (DB 연동, 로그인 필요)
// ==============================================================
// 추천 메뉴를 장바구니에 담습니다.
async function addToCart(menuId, temperature, quantity) {
    if (!isLoggedIn()) {
        appendMessage("bot", "장바구니에 담으려면 먼저 로그인해 주세요.");
        return;
    }
    const response = await fetch("/api/orders/cart/add", {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ menu_id: menuId, temperature, quantity, option_note: "" }),
    });
    if (response.status === 401) {
        handleUnauthorized();
        return;
    }
    const data = await response.json();
    if (response.ok) {
        renderCart(data.items, data.total_price);
        appendMessage("bot", "장바구니에 담았습니다.");
    } else {
        appendMessage("bot", data.detail || "장바구니에 담지 못했습니다.");
    }
}

// 현재 장바구니를 서버에서 불러옵니다.
async function loadCart() {
    if (!isLoggedIn()) {
        renderCart([], 0);
        return;
    }
    const response = await fetch("/api/orders/cart", { headers: authHeaders() });
    if (response.status === 401) {
        handleUnauthorized();
        return;
    }
    const data = await response.json();
    renderCart(data.items, data.total_price);
}

// 챗봇 메시지를 서버로 전송합니다.
async function sendChat(message) {
    submitButton.disabled = true;
    submitButton.textContent = "처리 중...";
    appendMessage("bot", "주문 의도를 분석하고 메뉴를 찾고 있습니다...");
    const response = await fetch("/api/chat", {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ message, top_k: Number(topKSelect.value) }),
    });
    const data = await response.json();
    updateAnalysis(data.intent, data.confidence);
    renderRecommendations(data.recommendations, data.temperature, data.quantity);
    renderCart(data.cart, data.total);
    appendMessage("bot", data.message);
    submitButton.disabled = false;
    submitButton.textContent = "☕ 전송";
}

// ==============================================================
// 인증 (회원가입 / 로그인 / 로그아웃)
// ==============================================================
// 인증 안내 메시지를 표시합니다.
function showAuthMessage(text, isError = false) {
    authMessage.textContent = text;
    authMessage.classList.toggle("error", isError);
}

// 401 응답을 만나면 로그아웃 처리합니다.
function handleUnauthorized() {
    clearToken();
    updateAuthUI(null);
    appendMessage("bot", "로그인이 만료되었습니다. 다시 로그인해 주세요.");
}

// 로그인 상태에 따라 화면을 갱신합니다.
function updateAuthUI(user) {
    if (user) {
        authForms.classList.add("hidden");
        userInfo.classList.remove("hidden");
        welcomeText.textContent = `${user.name}님 환영합니다`;
        loadCart();
        loadOrders();
    } else {
        authForms.classList.remove("hidden");
        userInfo.classList.add("hidden");
        renderCart([], 0);
        orderList.textContent = "로그인 후 주문내역을 확인할 수 있습니다.";
    }
}

// 로그인/회원가입 탭을 전환합니다.
document.querySelectorAll(".auth-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
        document.querySelectorAll(".auth-tab").forEach((t) => t.classList.remove("active"));
        tab.classList.add("active");
        showAuthMessage("");
        if (tab.dataset.tab === "login") {
            loginForm.classList.remove("hidden");
            signupForm.classList.add("hidden");
        } else {
            signupForm.classList.remove("hidden");
            loginForm.classList.add("hidden");
        }
    });
});

// 회원가입 폼 제출을 처리합니다.
signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = document.getElementById("signupUsername").value.trim();
    const name = document.getElementById("signupName").value.trim();
    const password = document.getElementById("signupPassword").value;
    const response = await fetch("/auth/signup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, name, password }),
    });
    const data = await response.json();
    if (response.ok) {
        showAuthMessage("회원가입이 완료되었습니다. 로그인해 주세요.");
        // 회원가입 성공 후 로그인 탭으로 전환합니다.
        document.querySelector('.auth-tab[data-tab="login"]').click();
        document.getElementById("loginUsername").value = username;
    } else {
        const detail = typeof data.detail === "string" ? data.detail : "회원가입에 실패했습니다.";
        showAuthMessage(detail, true);
    }
});

// 로그인 폼 제출을 처리합니다.
loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = document.getElementById("loginUsername").value.trim();
    const password = document.getElementById("loginPassword").value;
    // OAuth2 로그인은 form 형식(username/password)을 사용합니다.
    const body = new URLSearchParams();
    body.append("username", username);
    body.append("password", password);
    const response = await fetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: body.toString(),
    });
    const data = await response.json();
    if (response.ok) {
        setToken(data.access_token);
        showAuthMessage("");
        loginForm.reset();
        await fetchMe();
        appendMessage("bot", "로그인되었습니다. 이제 메뉴를 장바구니에 담을 수 있어요.");
    } else {
        const detail = typeof data.detail === "string" ? data.detail : "로그인에 실패했습니다.";
        showAuthMessage(detail, true);
    }
});

// 로그아웃 버튼을 처리합니다.
logoutButton.addEventListener("click", () => {
    clearToken();
    updateAuthUI(null);
    appendMessage("bot", "로그아웃되었습니다.");
});

// 현재 로그인 사용자 정보를 조회합니다.
async function fetchMe() {
    if (!isLoggedIn()) {
        updateAuthUI(null);
        return;
    }
    const response = await fetch("/auth/me", { headers: authHeaders() });
    if (response.ok) {
        const user = await response.json();
        updateAuthUI(user);
    } else {
        clearToken();
        updateAuthUI(null);
    }
}

// ==============================================================
// 주문내역
// ==============================================================
// 주문내역을 서버에서 불러와 화면에 그립니다.
async function loadOrders() {
    if (!isLoggedIn()) {
        orderList.textContent = "로그인 후 주문내역을 확인할 수 있습니다.";
        return;
    }
    const response = await fetch("/api/orders", { headers: authHeaders() });
    if (response.status === 401) {
        handleUnauthorized();
        return;
    }
    const orders = await response.json();
    orderList.innerHTML = "";
    if (!orders || orders.length === 0) {
        orderList.textContent = "주문내역이 없습니다.";
        return;
    }
    orders.forEach((order) => {
        const row = document.createElement("div");
        row.className = "order-item";
        row.textContent = `#${order.id} · ${order.status} · ${order.item_count}건 · ${formatWon(order.total_price)} · ${formatDate(order.created_at)}`;
        orderList.appendChild(row);
    });
}

// ==============================================================
// 이벤트 등록
// ==============================================================
// 채팅 폼 제출을 처리합니다.
chatForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = messageInput.value.trim();
    if (!message) return;
    appendMessage("user", message);
    messageInput.value = "";
    await sendChat(message);
});

// 빠른 입력 버튼을 처리합니다.
document.querySelectorAll(".chip").forEach((button) => {
    button.addEventListener("click", () => {
        messageInput.value = button.dataset.example;
        messageInput.focus();
    });
});

// 장바구니 비우기 버튼을 처리합니다.
clearCartButton.addEventListener("click", async () => {
    if (!isLoggedIn()) {
        appendMessage("bot", "로그인 후 이용할 수 있습니다.");
        return;
    }
    const response = await fetch("/api/orders/cart/clear", { method: "POST", headers: authHeaders() });
    if (response.status === 401) {
        handleUnauthorized();
        return;
    }
    const data = await response.json();
    renderCart(data.items, data.total_price);
    appendMessage("bot", "장바구니를 비웠습니다.");
});

// 결제 버튼을 처리합니다.
checkoutButton.addEventListener("click", async () => {
    if (!isLoggedIn()) {
        appendMessage("bot", "결제하려면 먼저 로그인해 주세요.");
        return;
    }
    const response = await fetch("/api/orders/checkout", {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ method: "demo" }),
    });
    if (response.status === 401) {
        handleUnauthorized();
        return;
    }
    const data = await response.json();
    if (data.ok) {
        appendMessage("bot", `${data.message}\n주문번호 #${data.order.id} / 결제금액 ${formatWon(data.payment.amount)}`);
        renderCart([], 0);      // 결제 후 장바구니를 비웁니다.
        loadOrders();           // 주문내역을 갱신합니다.
    } else {
        appendMessage("bot", data.message || "결제에 실패했습니다.");
    }
});

// 주문내역 새로고침 버튼을 처리합니다.
refreshOrdersButton.addEventListener("click", loadOrders);

// ==============================================================
// 서버 상태 확인 및 초기화
// ==============================================================
// 서버 상태를 확인합니다.
async function checkHealth() {
    const response = await fetch("/api/health");
    const data = await response.json();
    serverStatus.textContent = data.openai_ready ? "OpenAI 연결 준비됨" : "로컬 모드";
}

// 페이지 로드 시 초기화합니다.
checkHealth();   // 서버 상태를 표시합니다.
fetchMe();       // 저장된 토큰으로 로그인 상태를 복원합니다.

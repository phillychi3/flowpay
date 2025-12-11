const API_BASE_URL = 'http://localhost:8000/api/v1';

interface User {
	id: string;
	discord_id: string;
	username: string;
	avatar?: string;
	email?: string;
}

interface AuthState {
	user: User;
	expiresAt: number;
}

function setCookie(name: string, value: string, days: number) {
	const expires = new Date();
	expires.setTime(expires.getTime() + days * 24 * 60 * 60 * 1000);
	document.cookie = `${name}=${value};expires=${expires.toUTCString()};path=/;SameSite=Lax`;
}

function getCookie(name: string): string | null {
	const nameEQ = name + '=';
	const ca = document.cookie.split(';');
	for (let i = 0; i < ca.length; i++) {
		let c = ca[i];
		while (c.charAt(0) === ' ') c = c.substring(1, c.length);
		if (c.indexOf(nameEQ) === 0) return c.substring(nameEQ.length, c.length);
	}
	return null;
}

function deleteCookie(name: string) {
	document.cookie = `${name}=;expires=Thu, 01 Jan 1970 00:00:00 UTC;path=/;`;
}

// Token state
let authToken = $state<string | null>(null);
let currentUser = $state<User | null>(null);
let isLoading = $state(false);

// Export getter for authentication status
export function isAuthenticated() {
	return !!authToken && !!currentUser;
}

// Initialize from cookie and localStorage
export function initAuth() {
	if (typeof window === 'undefined') return;

	// 從 cookie 取得 token
	const token = getCookie('auth_token');

	// 從 localStorage 取得使用者資料
	const storedAuth = localStorage.getItem('auth_state');

	if (token && storedAuth) {
		try {
			const authState: AuthState = JSON.parse(storedAuth);

			// 檢查是否過期 (給 5 分鐘緩衝)
			if (authState.expiresAt > Date.now() + 5 * 60 * 1000) {
				authToken = token;
				currentUser = authState.user;
			} else {
				// Token 已過期,清除
				deleteCookie('auth_token');
				localStorage.removeItem('auth_state');
			}
		} catch (error) {
			console.error('Failed to parse auth state:', error);
			deleteCookie('auth_token');
			localStorage.removeItem('auth_state');
		}
	}
}

// Login with token and user data
export function login(token: string, user: User) {
	authToken = token;
	currentUser = user;

	if (typeof window !== 'undefined') {
		// JWT token 通常有效期為 24 小時
		const expiresAt = Date.now() + 24 * 60 * 60 * 1000;

		// 儲存 token 到 cookie (1 天)
		setCookie('auth_token', token, 1);

		// 儲存使用者資料到 localStorage
		const authState: AuthState = {
			user,
			expiresAt
		};

		localStorage.setItem('auth_state', JSON.stringify(authState));
	}
}

// Logout
export function logout() {
	authToken = null;
	currentUser = null;
	if (typeof window !== 'undefined') {
		deleteCookie('auth_token');
		localStorage.removeItem('auth_state');
	}
}

// Fetch current user from API
async function fetchCurrentUser() {
	if (!authToken) return;

	isLoading = true;
	try {
		const response = await fetch(`${API_BASE_URL}/auth/discord/user`, {
			headers: {
				Authorization: `Bearer ${authToken}`
			}
		});

		if (!response.ok) {
			// Token invalid or expired
			logout();
			return;
		}

		const user = await response.json();
		currentUser = user;

		// 更新 localStorage 中的使用者資料
		if (typeof window !== 'undefined') {
			const storedAuth = localStorage.getItem('auth_state');
			if (storedAuth) {
				const authState: AuthState = JSON.parse(storedAuth);
				authState.user = user;
				localStorage.setItem('auth_state', JSON.stringify(authState));
			}
		}
	} catch (error) {
		console.error('Failed to fetch current user:', error);
		logout();
	} finally {
		isLoading = false;
	}
}

// Export getters for reactive access
export function getAuthToken() {
	return authToken;
}

export function getCurrentUser() {
	return currentUser;
}

export function getIsLoading() {
	return isLoading;
}

const API_BASE_URL = 'http://localhost:8000/api/v1';

export async function getLoginUrl(): Promise<string> {
	const response = await fetch(`${API_BASE_URL}/auth/discord/login`);
	if (!response.ok) {
		throw new Error('Failed to get login URL');
	}
	const data = await response.json();
	return data.auth_url;
}

export async function handleCallback(code: string) {
	const response = await fetch(`${API_BASE_URL}/auth/discord/callback?code=${code}`);
	if (!response.ok) {
		const error = await response.json();
		throw new Error(error.detail || 'Failed to complete login');
	}
	return await response.json();
}

export async function getCurrentUser(token: string) {
	const response = await fetch(`${API_BASE_URL}/auth/discord/user`, {
		headers: {
			Authorization: `Bearer ${token}`
		}
	});
	if (!response.ok) {
		throw new Error('Failed to get current user');
	}
	return await response.json();
}

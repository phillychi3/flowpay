import { redirect } from '@sveltejs/kit';
import type { Handle } from '@sveltejs/kit';

const publicRoutes = ['/login', '/auth/callback'];

export const handle: Handle = async ({ event, resolve }) => {
	const { url, cookies } = event;

	const isPublicRoute = publicRoutes.some((route) => url.pathname.startsWith(route));

	const authToken = cookies.get('auth_token');
	const isAuthenticated = !!authToken;

	if (!isAuthenticated && !isPublicRoute) {
		const redirectTo = url.pathname + url.search;
		throw redirect(303, `/login?redirect=${encodeURIComponent(redirectTo)}`);
	}

	if (isAuthenticated && url.pathname === '/login') {
		throw redirect(303, '/');
	}

	const response = await resolve(event);
	return response;
};

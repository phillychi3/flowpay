import { apiGet } from './client';
import type { Guild } from '$lib/types';

/**
 * 取得 Bot 所加入的 Discord 伺服器列表
 */
export async function getBotGuilds(): Promise<Guild[]> {
	return apiGet<Guild[]>('/bot/guilds');
}

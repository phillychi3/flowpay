import { apiGet } from './client';
import type { Guild, GuildMember } from '$lib/types';

/**
 * 取得使用者所屬的 Discord Guilds
 */
export async function getUserGuilds(): Promise<Guild[]> {
	return apiGet<Guild[]>('/users/me/guilds');
}

/**
 * 取得 Guild 的成員列表
 */
export async function getGuildMembers(guildId: string): Promise<GuildMember[]> {
	return apiGet<GuildMember[]>(`/discord/guilds/${guildId}/members`);
}

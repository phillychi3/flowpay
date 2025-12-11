import { getUserGuilds, getGuildMembers as fetchGuildMembers } from '$lib/api/guilds';
import type { Guild, GuildMember } from '$lib/types';

let guilds = $state<Guild[]>([]);
let currentGuild = $state<Guild | null>(null);
let guildMembersCache = $state<Record<string, GuildMember[]>>({});
let isLoading = $state(false);
let error = $state<string>('');

const GUILDS_CACHE_TIME = 15 * 60 * 1000; // 15 分鐘
const MEMBERS_CACHE_TIME = 5 * 60 * 1000; // 5 分鐘

let guildsLastFetch = 0;
let membersLastFetch: Record<string, number> = {};

/**
 * 載入使用者所屬的 Guilds (帶快取)
 */
export async function loadGuilds(forceRefresh = false) {
	const now = Date.now();

	// 檢查快取
	if (!forceRefresh && guilds.length > 0 && now - guildsLastFetch < GUILDS_CACHE_TIME) {
		return guilds;
	}

	isLoading = true;
	error = '';
	try {
		guilds = await getUserGuilds();
		guildsLastFetch = now;
	} catch (err) {
		error = err instanceof Error ? err.message : '載入伺服器列表失敗';
		throw err;
	} finally {
		isLoading = false;
	}

	return guilds;
}

/**
 * 載入 Guild 的成員列表 (帶快取)
 */
export async function loadGuildMembers(
	guildId: string,
	forceRefresh = false
): Promise<GuildMember[]> {
	const now = Date.now();

	// 檢查快取
	if (
		!forceRefresh &&
		guildMembersCache[guildId] &&
		membersLastFetch[guildId] &&
		now - membersLastFetch[guildId] < MEMBERS_CACHE_TIME
	) {
		return guildMembersCache[guildId];
	}

	isLoading = true;
	error = '';
	try {
		const members = await fetchGuildMembers(guildId);
		guildMembersCache[guildId] = members;
		membersLastFetch[guildId] = now;
		return members;
	} catch (err) {
		error = err instanceof Error ? err.message : '載入成員列表失敗';
		throw err;
	} finally {
		isLoading = false;
	}
}

/**
 * 設定當前選中的 Guild
 */
export function setCurrentGuild(guild: Guild | null) {
	currentGuild = guild;
}

/**
 * 取得特定 Guild 的快取成員 (不呼叫 API)
 */
export function getCachedMembers(guildId: string): GuildMember[] | undefined {
	return guildMembersCache[guildId];
}

/**
 * 取得特定 Guild 的成員列表 (從快取)
 * 如果快取不存在,返回空陣列
 */
export function getGuildMembers(guildId: string): GuildMember[] {
	return guildMembersCache[guildId] || [];
}

/**
 * 清除快取
 */
export function clearCache() {
	guildMembersCache = {};
	membersLastFetch = {};
	guildsLastFetch = 0;
}

/**
 * 清除所有狀態
 */
export function clearGuilds() {
	guilds = [];
	currentGuild = null;
	clearCache();
	error = '';
}

// Getters
export function getGuilds() {
	return guilds;
}

export function getCurrentGuild() {
	return currentGuild;
}

export function getIsLoading() {
	return isLoading;
}

export function getError() {
	return error;
}

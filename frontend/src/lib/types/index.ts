export type BillStatus = 'open' | 'settled';

export interface Bill {
	_id: string;
	title: string;
	description: string;
	creator_id: string;
	participants: string[];
	total_amount: number;
	status: BillStatus;
	guild_id: string | null;
	channel_id: string | null;
	created_at: string;
	updated_at: string;
}

export interface BillCreate {
	title: string;
	description?: string;
	participants?: string[];
	guild_id?: string;
	channel_id?: string;
}

export interface BillUpdate {
	title?: string;
	description?: string;
	participants?: string[];
	status?: BillStatus;
}

export interface BillDetail extends Bill {
	items: Item[];
}

export type SplitMethod = 'equal' | 'custom' | 'percentage';

export interface ItemParticipant {
	user_id: string;
	shares: number;
}

export interface Item {
	_id: string;
	bill_id: string;
	name: string;
	amount: number;
	payer_id: string;
	split_method: SplitMethod;
	participants: ItemParticipant[];
	custom_splits?: Record<string, number>;
	created_at: string;
	updated_at: string;
}

export interface ItemCreate {
	name: string;
	amount: number;
	payer_id: string;
	split_method: SplitMethod;
	participants: ItemParticipant[];
	custom_splits?: Record<string, number>;
}

export interface ItemUpdate {
	name?: string;
	amount?: number;
	payer_id?: string;
	split_method?: SplitMethod;
	participants?: ItemParticipant[];
	custom_splits?: Record<string, number>;
}

export interface Balance {
	user_id: string;
	balance: number;
}

export interface Transaction {
	from_user_id: string;
	to_user_id: string;
	amount: number;
}

export interface Settlement {
	_id: string;
	bill_id: string;
	balances: Balance[];
	transactions: Transaction[];
	created_at: string;
}

export interface Guild {
	id: string;
	name: string;
	icon: string | null;
	owner: boolean;
}

export interface GuildMember {
	discord_id: string;
	username: string;
	avatar: string | null;
	avatar_url: string | null;
	bot: boolean;
}

export interface User {
	discord_id: string;
	username: string;
	discriminator: string;
	avatar: string | null;
	email: string | null;
}

export interface ApiErrorResponse {
	detail: string;
}

export interface PaginatedResponse<T> {
	items: T[];
	total: number;
	skip: number;
	limit: number;
}

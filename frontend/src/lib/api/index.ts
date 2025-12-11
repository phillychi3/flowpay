export * from './client';

// 匯出各模組 API
import * as auth from './auth';
import * as bills from './bills';
import * as items from './items';
import * as settlements from './settlements';
import * as guilds from './guilds';
import * as bot from './bot';
import * as ocr from './ocr';

export const apiClient = {
	// Auth APIs
	...auth,

	// Bills APIs
	...bills,

	// Items APIs
	...items,

	// Settlements APIs
	...settlements,

	// Guilds APIs
	...guilds,

	// Bot APIs
	...bot,

	// OCR APIs
	...ocr
};

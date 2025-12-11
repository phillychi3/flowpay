<script lang="ts">
	import type { ItemCreate, SplitMethod, Item } from '$lib/types';
	import { LoadingSpinner } from '$lib/components';

	interface Props {
		isOpen: boolean;
		participants: string[]; // Bill 的參與者列表
		onClose: () => void;
		onSubmit: (item: ItemCreate) => Promise<void>;
		initialData?: Item; // 編輯模式: 傳入現有項目資料
	}

	let { isOpen = $bindable(false), participants, onClose, onSubmit, initialData }: Props = $props();

	// 判斷是編輯還是新增模式
	let isEditMode = $derived(!!initialData);

	// 表單狀態
	let name = $state('');
	let amount = $state('');
	let payerId = $state('');
	let splitMethod = $state<SplitMethod>('equal');
	let selectedParticipants = $state<string[]>([]);
	let customSplits = $state<Record<string, string>>({});

	// UI 狀態
	let isSubmitting = $state(false);
	let errors = $state<Record<string, string>>({});

	// 當 modal 開啟時,重置表單或載入初始資料
	let previousIsOpen = false;
	$effect(() => {
		// 只在 isOpen 從 false 變成 true 時執行
		if (isOpen && !previousIsOpen) {
			if (isEditMode && initialData) {
				loadInitialData(initialData);
			} else {
				resetForm();
				selectedParticipants = [...participants]; // 預設選擇所有參與者
				// 初始化 custom splits
				const newCustomSplits: Record<string, string> = {};
				participants.forEach((p) => {
					newCustomSplits[p] = '';
				});
				customSplits = newCustomSplits;
			}
		}
		previousIsOpen = isOpen;
	});

	function loadInitialData(item: Item) {
		name = item.name;
		amount = (item.amount / 100).toString(); // cents 轉 dollars
		payerId = item.payer_id;
		splitMethod = item.split_method;

		// 從 ItemParticipant[] 提取 user_id
		selectedParticipants = item.participants.map((p) => p.user_id);

		// 載入 shares 到 custom splits
		customSplits = {};
		for (const participant of item.participants) {
			if (item.split_method === 'custom') {
				// 自訂金額: shares 是 cents
				customSplits[participant.user_id] = (participant.shares / 100).toString();
			} else if (item.split_method === 'percentage') {
				// 百分比: shares 是百分比值
				customSplits[participant.user_id] = participant.shares.toString();
			}
		}

		errors = {};
	}

	function resetForm() {
		name = '';
		amount = '';
		payerId = participants[0] || '';
		splitMethod = 'equal';
		selectedParticipants = [];
		customSplits = {};
		errors = {};
	}

	function validateForm(): boolean {
		errors = {};

		if (!name.trim()) {
			errors.name = '請輸入項目名稱';
		}

		const amountNum = parseFloat(amount);
		if (!amount || isNaN(amountNum) || amountNum <= 0) {
			errors.amount = '請輸入有效的金額';
		}

		if (!payerId) {
			errors.payer_id = '請選擇付款人';
		}

		if (selectedParticipants.length === 0) {
			errors.participants = '請至少選擇一位參與者';
		}

		// 驗證自訂分攤金額
		if (splitMethod === 'custom') {
			let totalCustom = 0;
			for (const participantId of selectedParticipants) {
				const split = parseFloat(customSplits[participantId] || '0');
				if (isNaN(split) || split < 0) {
					errors.custom_splits = '請輸入有效的分攤金額';
					break;
				}
				totalCustom += split;
			}

			// 檢查總和是否等於項目金額 (允許 1 cent 誤差)
			if (!errors.custom_splits && Math.abs(totalCustom - amountNum) > 0.01) {
				errors.custom_splits = `分攤總和 ($${totalCustom.toFixed(2)}) 必須等於項目金額 ($${amountNum.toFixed(2)})`;
			}
		}

		// 驗證百分比分攤
		if (splitMethod === 'percentage') {
			let totalPercentage = 0;
			for (const participantId of selectedParticipants) {
				const percentage = parseFloat(customSplits[participantId] || '0');
				if (isNaN(percentage) || percentage < 0 || percentage > 100) {
					errors.custom_splits = '請輸入有效的百分比 (0-100)';
					break;
				}
				totalPercentage += percentage;
			}

			// 檢查總和是否為 100%
			if (!errors.custom_splits && Math.abs(totalPercentage - 100) > 0.01) {
				errors.custom_splits = `百分比總和必須為 100% (目前: ${totalPercentage.toFixed(1)}%)`;
			}
		}

		return Object.keys(errors).length === 0;
	}

	async function handleSubmit() {
		if (!validateForm()) return;

		isSubmitting = true;

		try {
			// 將參與者轉換為 ItemParticipant 格式
			const itemParticipants = selectedParticipants.map((participantId) => {
				let shares = 1.0; // 預設份數

				// 根據分攤方式計算份數
				if (splitMethod === 'custom') {
					// 自訂金額: shares = 金額 (cents)
					shares = Math.round(parseFloat(customSplits[participantId] || '0') * 100);
				} else if (splitMethod === 'percentage') {
					// 百分比: shares = 百分比值
					shares = parseFloat(customSplits[participantId] || '0');
				}
				// equal 模式: 保持 shares = 1.0

				return {
					user_id: participantId,
					shares: shares
				};
			});

			const itemData: ItemCreate = {
				name: name.trim(),
				amount: Math.round(parseFloat(amount) * 100), // 轉換為 cents
				payer_id: payerId,
				split_method: splitMethod,
				participants: itemParticipants
			};

			await onSubmit(itemData);
			isOpen = false;
			resetForm();
		} catch (err) {
			errors.submit = err instanceof Error ? err.message : '新增項目失敗';
		} finally {
			isSubmitting = false;
		}
	}

	function toggleParticipant(participantId: string) {
		if (selectedParticipants.includes(participantId)) {
			selectedParticipants = selectedParticipants.filter((p) => p !== participantId);
		} else {
			selectedParticipants = [...selectedParticipants, participantId];
		}
	}

	function selectAllParticipants() {
		selectedParticipants = [...participants];
	}

	function clearParticipants() {
		selectedParticipants = [];
	}
</script>

{#if isOpen}
	<!-- Modal Backdrop -->
	<!-- svelte-ignore a11y_click_events_have_key_events -->
	<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
	<div
		class="fixed inset-0 z-40 flex items-center justify-center bg-black/50 p-4"
		onclick={onClose}
		role="button"
		tabindex="-1"
	>
		<!-- Modal Content -->
		<!-- svelte-ignore a11y_click_events_have_key_events -->
		<!-- svelte-ignore a11y_no_static_element_interactions -->
		<div
			class="max-h-[90vh] w-full max-w-2xl overflow-y-auto card preset-outlined-surface-200-800"
			onclick={(e) => e.stopPropagation()}
			role="dialog"
			aria-modal="true"
			tabindex="0"
		>
			<header
				class="sticky top-0 z-10 flex items-center justify-between bg-surface-50 p-4 dark:bg-surface-900"
			>
				<h2 class="h2">{isEditMode ? '編輯項目' : '新增項目'}</h2>
				<button onclick={onClose} class="btn-icon preset-tonal-surface" aria-label="關閉">
					<svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M6 18L18 6M6 6l12 12"
						/>
					</svg>
				</button>
			</header>

			<form
				onsubmit={(e) => {
					e.preventDefault();
					handleSubmit();
				}}
				class="space-y-6 bg-surface-50 p-6 dark:bg-surface-900"
			>
				{#if errors.submit}
					<div class="alert preset-filled-error-500">
						<svg class="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
							/>
						</svg>
						<div class="alert-message">
							<p>{errors.submit}</p>
						</div>
					</div>
				{/if}

				<!-- Item Name -->
				<div>
					<label for="item-name" class="label mb-2">
						<span>項目名稱 <span class="text-error-500">*</span></span>
					</label>
					<input
						id="item-name"
						type="text"
						class="input"
						placeholder="例如: 晚餐、交通費"
						bind:value={name}
						oninput={() => (errors.name = '')}
						disabled={isSubmitting}
					/>
					{#if errors.name}
						<p class="mt-1 text-sm text-error-500">{errors.name}</p>
					{/if}
				</div>

				<!-- Amount -->
				<div>
					<label for="item-amount" class="label mb-2">
						<span>金額 <span class="text-error-500">*</span></span>
					</label>
					<input
						id="item-amount"
						type="number"
						step="0.01"
						min="0"
						class="input"
						placeholder="0.00"
						bind:value={amount}
						oninput={() => (errors.amount = '')}
						disabled={isSubmitting}
					/>
					{#if errors.amount}
						<p class="mt-1 text-sm text-error-500">{errors.amount}</p>
					{/if}
				</div>

				<!-- Payer -->
				<div>
					<label for="payer" class="label mb-2">
						<span>付款人 <span class="text-error-500">*</span></span>
					</label>
					<select
						id="payer"
						class="select"
						bind:value={payerId}
						onchange={() => (errors.payer_id = '')}
						disabled={isSubmitting}
					>
						<option value="">選擇付款人</option>
						{#each participants as participant}
							<option value={participant}>{participant}</option>
						{/each}
					</select>
					{#if errors.payer_id}
						<p class="mt-1 text-sm text-error-500">{errors.payer_id}</p>
					{/if}
				</div>

				<!-- Split Method -->
				<div>
					<label for="split-method" class="label mb-2">
						<span>分攤方式</span>
					</label>
					<select id="split-method" class="select" bind:value={splitMethod} disabled={isSubmitting}>
						<option value="equal">平均分攤</option>
						<option value="custom">自訂金額</option>
						<option value="percentage">按比例分攤</option>
					</select>
				</div>

				<!-- Participants Selection -->
				<div>
					<div class="label mb-2 flex items-center justify-between">
						<span>參與者 <span class="text-error-500">*</span></span>
						<div class="flex gap-2">
							<button
								type="button"
								onclick={selectAllParticipants}
								class="btn preset-tonal-surface btn-sm"
								disabled={isSubmitting}
							>
								全選
							</button>
							<button
								type="button"
								onclick={clearParticipants}
								class="btn preset-tonal-surface btn-sm"
								disabled={isSubmitting}
							>
								清除
							</button>
						</div>
					</div>

					<div class="max-h-48 space-y-2 overflow-y-auto card preset-tonal-surface p-3">
						{#each participants as participant}
							<label
								class="flex cursor-pointer items-center gap-3 rounded p-2 hover:bg-surface-200 dark:hover:bg-surface-700"
							>
								<input
									type="checkbox"
									class="checkbox"
									checked={selectedParticipants.includes(participant)}
									onchange={() => toggleParticipant(participant)}
									disabled={isSubmitting}
								/>
								<span class="flex-1">{participant}</span>

								<!-- Custom Split Input -->
								{#if splitMethod === 'custom' && selectedParticipants.includes(participant)}
									<input
										type="number"
										step="0.01"
										min="0"
										class="input w-24"
										placeholder="0.00"
										bind:value={customSplits[participant]}
										disabled={isSubmitting}
									/>
								{:else if splitMethod === 'percentage' && selectedParticipants.includes(participant)}
									<input
										type="number"
										step="0.1"
										min="0"
										max="100"
										class="input w-20"
										placeholder="0"
										bind:value={customSplits[participant]}
										disabled={isSubmitting}
									/>
									<span class="text-sm">%</span>
								{/if}
							</label>
						{/each}
					</div>

					{#if errors.participants}
						<p class="mt-1 text-sm text-error-500">{errors.participants}</p>
					{/if}
					{#if errors.custom_splits}
						<p class="mt-1 text-sm text-error-500">{errors.custom_splits}</p>
					{/if}
				</div>

				<!-- Action Buttons -->
				<div class="flex justify-end gap-3">
					<button
						type="button"
						onclick={onClose}
						class="btn preset-tonal-surface"
						disabled={isSubmitting}
					>
						取消
					</button>
					<button
						type="submit"
						class="btn min-w-[120px] preset-filled-primary-500"
						disabled={isSubmitting}
					>
						{#if isSubmitting}
							<span class="flex items-center gap-2">
								<LoadingSpinner size="sm" />
								{isEditMode ? '更新中...' : '新增中...'}
							</span>
						{:else}
							{isEditMode ? '更新項目' : '新增項目'}
						{/if}
					</button>
				</div>
			</form>
		</div>
	</div>
{/if}

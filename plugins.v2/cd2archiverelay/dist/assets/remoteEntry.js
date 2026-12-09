// MoviePilot V2/Neo Vue Federation remoteEntry for CD2ArchiveRelay (115 秒传接力)
// Zero-build native ES module using host shared Vue 3.5 + Vuetify 3.7 components.

let sharedScope = null;
let vuePromise = null;

async function loadVue() {
  if (vuePromise) return vuePromise;
  vuePromise = (async () => {
    const scope = sharedScope || (globalThis.__federation_shared__ && globalThis.__federation_shared__.default) || {};
    const vueMap = scope.vue || {};
    const entry = vueMap['3.5.13'] || Object.values(vueMap)[0];
    if (!entry || typeof entry.get !== 'function') {
      throw new Error('Vue shared runtime unavailable');
    }
    const factory = await entry.get();
    return typeof factory === 'function' ? factory() : factory;
  })();
  return vuePromise;
}

async function createPageComponent() {
  const Vue = await loadVue();
  const { defineComponent, h, ref, computed, watch, onMounted, onUnmounted, resolveComponent } = Vue;

  return defineComponent({
    name: 'CD2ArchiveRelayPage',
    props: {
      api: { type: Object, required: true },
      show_switch: { type: Boolean, default: true },
    },
    emits: ['close', 'switch', 'action'],
    setup(props) {
      const loading = ref(false);
      const scanning = ref(false);
      const errorMsg = ref('');

      const runningCount = ref(0);
      const waitingCount = ref(0);
      const queueTotal = ref(0);
      const queuePage = ref(1);
      const queuePages = ref(1);
      const queueItems = ref([]);

      const historyAllTotal = ref(0);
      const historyTotal = ref(0);
      const historyPage = ref(1);
      const historyPages = ref(1);
      const historyItems = ref([]);

      const searchQuery = ref('');
      const statusFilter = ref('all');

      let pollTimer = null;
      let searchTimer = null;
      let destroyed = false;
      let inflight = false;

      async function fetchStatus(silent = false) {
        if (destroyed || inflight) return;
        inflight = true;
        if (!silent) loading.value = true;
        try {
          const data = await props.api.get('plugin/CD2ArchiveRelay/status', {
            params: {
              q: searchQuery.value.trim(),
              status_filter: statusFilter.value,
              history_page: historyPage.value,
              history_size: 10,
              queue_page: queuePage.value,
              queue_size: 5,
            },
          });
          if (destroyed || !data) return;
          errorMsg.value = '';
          runningCount.value = Number(data.running_count || 0);
          waitingCount.value = Number(data.waiting_count || 0);
          queueTotal.value = Number(data.queue_total || 0);
          queuePage.value = Number(data.queue_page || 1);
          queuePages.value = Math.max(1, Number(data.queue_pages || 1));
          queueItems.value = Array.isArray(data.queue_items) ? data.queue_items : [];

          historyAllTotal.value = Number(data.history_all_total || 0);
          historyTotal.value = Number(data.history_total || 0);
          historyPage.value = Number(data.history_page || 1);
          historyPages.value = Math.max(1, Number(data.history_pages || 1));
          historyItems.value = Array.isArray(data.history_items) ? data.history_items : [];
        } catch (err) {
          if (!silent) {
            errorMsg.value = (err && err.message) ? String(err.message) : '获取插件状态失败';
          }
        } finally {
          inflight = false;
          if (!silent) loading.value = false;
          schedulePoll();
        }
      }

      function schedulePoll() {
        if (pollTimer) {
          clearTimeout(pollTimer);
          pollTimer = null;
        }
        if (destroyed) return;
        const intervalMs = (runningCount.value > 0 || waitingCount.value > 0) ? 2000 : 5000;
        pollTimer = setTimeout(() => fetchStatus(true), intervalMs);
      }

      async function triggerScan() {
        if (scanning.value) return;
        scanning.value = true;
        try {
          await props.api.post('plugin/CD2ArchiveRelay/scan');
          await fetchStatus(true);
        } catch (err) {
          errorMsg.value = (err && err.message) ? String(err.message) : '触发巡检失败';
        } finally {
          scanning.value = false;
        }
      }

      watch(searchQuery, () => {
        if (searchTimer) clearTimeout(searchTimer);
        searchTimer = setTimeout(() => {
          historyPage.value = 1;
          fetchStatus(true);
        }, 220);
      });

      watch(statusFilter, () => {
        historyPage.value = 1;
        fetchStatus(true);
      });

      watch(queuePage, () => fetchStatus(true));
      watch(historyPage, () => fetchStatus(true));

      onMounted(() => {
        fetchStatus(false);
      });

      onUnmounted(() => {
        destroyed = true;
        if (pollTimer) clearTimeout(pollTimer);
        if (searchTimer) clearTimeout(searchTimer);
      });

      const hasQueue = computed(() => queueItems.value.length > 0);
      const hasHistory = computed(() => historyItems.value.length > 0);

      function isSuccessStatus(st) {
        const s = String(st || '');
        return s.includes('成功') || s.includes('已移至');
      }

      return () => {
        const VBtn = resolveComponent('VBtn');
        const VChip = resolveComponent('VChip');
        const VDivider = resolveComponent('VDivider');
        const VIcon = resolveComponent('VIcon');
        const VPagination = resolveComponent('VPagination');
        const VProgressLinear = resolveComponent('VProgressLinear');
        const VTable = resolveComponent('VTable');
        const VTextField = resolveComponent('VTextField');

        const queueRows = queueItems.value.map((item, idx) => {
          const isRunning = item.state === 'running';
          const pct = Math.max(0, Math.min(100, Number(item.percent || 0)));
          const pctText = `${pct.toFixed(1)}%`;

          return h('tr', { key: `q-${idx}-${item.name}` }, [
            h('td', { style: 'width: 96px; white-space: nowrap;' }, [
              h(
                VChip,
                {
                  size: 'small',
                  color: isRunning ? 'primary' : 'default',
                  variant: isRunning ? 'tonal' : 'outlined',
                  label: true,
                },
                () => (isRunning ? '运行中' : '等待中')
              ),
            ]),
            h('td', { style: 'max-width: 460px; word-break: break-all;' }, item.name || ''),
            h('td', { style: 'width: 100px; white-space: nowrap;' }, item.size || ''),
            h('td', { style: 'min-width: 220px;' }, [
              isRunning
                ? h('div', { style: 'display: flex; flex-direction: column; gap: 4px;' }, [
                    h('div', { style: 'display: flex; justify-content: space-between; align-items: center; font-size: 12px;' }, [
                      h('span', { class: 'text-medium-emphasis' }, item.detail || item.stage || '处理中'),
                      h('strong', { style: 'font-variant-numeric: tabular-nums; margin-left: 8px;' }, pctText),
                    ]),
                    h(VProgressLinear, {
                      modelValue: pct,
                      color: 'primary',
                      height: 6,
                      rounded: true,
                    }),
                  ])
                : h('span', { class: 'text-medium-emphasis', style: 'font-size: 13px;' }, item.detail || item.stage || '排队中'),
            ]),
          ]);
        });

        const historyRows = historyItems.value.map((item, idx) => {
          const ok = isSuccessStatus(item.status);
          return h('tr', { key: `h-${idx}-${item.time}-${item.name}` }, [
            h('td', { style: 'width: 158px; white-space: nowrap; font-variant-numeric: tabular-nums;' }, item.time || ''),
            h('td', { style: 'max-width: 460px; word-break: break-all;' }, item.name || ''),
            h('td', { style: 'width: 100px; white-space: nowrap;' }, item.size || ''),
            h('td', { style: 'width: 96px; white-space: nowrap;' }, item.mode || ''),
            h('td', { style: 'width: 130px; white-space: nowrap;' }, [
              h(
                VChip,
                {
                  size: 'small',
                  color: ok ? 'success' : 'warning',
                  variant: 'tonal',
                  label: true,
                },
                () => item.status || ''
              ),
            ]),
          ]);
        });

        const filterButtons = [
          { key: 'all', label: '全部' },
          { key: 'success', label: '成功' },
          { key: 'fail', label: '失败/重试' },
        ].map(f =>
          h(
            VBtn,
            {
              key: f.key,
              size: 'small',
              variant: statusFilter.value === f.key ? 'tonal' : 'text',
              color: statusFilter.value === f.key ? 'primary' : 'default',
              onClick: () => { statusFilter.value = f.key; },
            },
            () => f.label
          )
        );

        return h('div', { style: 'padding: 12px 16px 16px; display: flex; flex-direction: column; gap: 16px;' }, [
          errorMsg.value
            ? h('div', { class: 'text-error', style: 'font-size: 13px;' }, errorMsg.value)
            : null,

          // Section 1: Running & Waiting Queue (5 per page + pagination)
          h('div', { style: 'display: flex; flex-direction: column; gap: 8px;' }, [
            h('div', { style: 'display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px;' }, [
              h('div', { style: 'display: flex; align-items: center; gap: 8px;' }, [
                h('span', { style: 'font-size: 15px; font-weight: 600;' }, '运行与等待队列'),
                h(VChip, { size: 'x-small', color: runningCount.value > 0 ? 'primary' : 'default', variant: 'tonal', label: true }, () => `运行中 ${runningCount.value}`),
                h(VChip, { size: 'x-small', color: waitingCount.value > 0 ? 'warning' : 'default', variant: 'tonal', label: true }, () => `等待中 ${waitingCount.value}`),
              ]),
              h('div', { style: 'display: flex; align-items: center; gap: 6px;' }, [
                h(
                  VBtn,
                  {
                    size: 'small',
                    variant: 'outlined',
                    loading: scanning.value,
                    prependIcon: 'mdi-play-outline',
                    onClick: triggerScan,
                  },
                  () => '立即巡检'
                ),
                h(
                  VBtn,
                  {
                    size: 'small',
                    variant: 'text',
                    icon: true,
                    loading: loading.value,
                    onClick: () => fetchStatus(false),
                  },
                  () => h(VIcon, { icon: 'mdi-refresh', size: 18 })
                ),
              ]),
            ]),

            hasQueue.value
              ? h(VTable, { density: 'compact', hover: true }, () => [
                  h('thead', null, [
                    h('tr', null, [
                      h('th', null, '状态'),
                      h('th', null, '文件名'),
                      h('th', null, '大小'),
                      h('th', null, '进度 / 排队状态'),
                    ]),
                  ]),
                  h('tbody', null, queueRows),
                ])
              : h('div', { class: 'text-medium-emphasis', style: 'text-align: center; padding: 14px 0; font-size: 13px;' }, '当前无正在运行或等待排队的任务'),

            queuePages.value > 1
              ? h('div', { style: 'display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; padding-top: 4px;' }, [
                  h('span', { class: 'text-medium-emphasis', style: 'font-size: 12px;' }, `共 ${queueTotal.value} 项 · 每页 5 项 · 第 ${queuePage.value}/${queuePages.value} 页`),
                  h(VPagination, {
                    modelValue: queuePage.value,
                    'onUpdate:modelValue': v => { queuePage.value = v; },
                    length: queuePages.value,
                    density: 'compact',
                    totalVisible: 5,
                  }),
                ])
              : null,
          ]),

          h(VDivider),

          // Section 2: History (10 per page + search + pagination)
          h('div', { style: 'display: flex; flex-direction: column; gap: 10px;' }, [
            h('div', { style: 'display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px;' }, [
              h('div', { style: 'display: flex; align-items: center; gap: 8px;' }, [
                h('span', { style: 'font-size: 15px; font-weight: 600;' }, '历史记录'),
                h('span', { class: 'text-medium-emphasis', style: 'font-size: 12px;' },
                  historyTotal.value === historyAllTotal.value
                    ? `共 ${historyTotal.value} 条`
                    : `匹配 ${historyTotal.value} / ${historyAllTotal.value} 条`
                ),
                h('div', { style: 'display: flex; align-items: center; gap: 2px; margin-left: 4px;' }, filterButtons),
              ]),
              h('div', { style: 'width: 280px; max-width: 100%;' }, [
                h(VTextField, {
                  modelValue: searchQuery.value,
                  'onUpdate:modelValue': v => { searchQuery.value = v || ''; },
                  placeholder: '搜索文件名、方式或结果…',
                  density: 'compact',
                  variant: 'outlined',
                  hideDetails: true,
                  clearable: true,
                  prependInnerIcon: 'mdi-magnify',
                }),
              ]),
            ]),

            hasHistory.value
              ? h(VTable, { density: 'compact', hover: true }, () => [
                  h('thead', null, [
                    h('tr', null, [
                      h('th', null, '时间'),
                      h('th', null, '文件名'),
                      h('th', null, '大小'),
                      h('th', null, '方式'),
                      h('th', null, '结果'),
                    ]),
                  ]),
                  h('tbody', null, historyRows),
                ])
              : h('div', { class: 'text-medium-emphasis', style: 'text-align: center; padding: 20px 0; font-size: 13px;' },
                  searchQuery.value.trim() || statusFilter.value !== 'all' ? '未找到匹配的历史记录' : '暂无 115 秒传/接力记录'
                ),

            historyTotal.value > 0
              ? h('div', { style: 'display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; padding-top: 4px;' }, [
                  h('span', { class: 'text-medium-emphasis', style: 'font-size: 12px;' }, `共 ${historyTotal.value} 条 · 每页 10 条 · 第 ${historyPage.value}/${historyPages.value} 页`),
                  historyPages.value > 1
                    ? h(VPagination, {
                        modelValue: historyPage.value,
                        'onUpdate:modelValue': v => { historyPage.value = v; },
                        length: historyPages.value,
                        density: 'compact',
                        totalVisible: 7,
                      })
                    : null,
                ])
              : null,
          ]),
        ]);
      };
    },
  });
}

async function createConfigComponent() {
  const Vue = await loadVue();
  const { defineComponent, h, ref, watch, resolveComponent } = Vue;

  const DEFAULTS = {
    enabled: false,
    notify: false,
    onlyonce: false,
    cookies_115: '',
    source_dir: '/link/mp_secupload',
    dest_115_dir: '/下载归档',
    retry_interval: 180,
    fallback_after_failures: 3,
    fallback_cd2_dir: '',
    legacy_cd2_src: '',
    delete_on_success: true,
    poll_interval: 15,
  };

  return defineComponent({
    name: 'CD2ArchiveRelayConfig',
    props: {
      initialConfig: { type: Object, default: () => ({}) },
      api: { type: Object, default: () => ({}) },
    },
    emits: ['save', 'close', 'switch'],
    setup(props, { emit }) {
      const form = ref({ ...DEFAULTS, ...(props.initialConfig || {}) });

      watch(
        () => props.initialConfig,
        val => {
          form.value = { ...DEFAULTS, ...(val || {}) };
        },
        { deep: true }
      );

      function handleSave() {
        const payload = {
          ...(props.initialConfig || {}),
          ...form.value,
          retry_interval: Number(form.value.retry_interval) || 180,
          fallback_after_failures: Number(form.value.fallback_after_failures ?? 3),
          poll_interval: Number(form.value.poll_interval) || 15,
        };
        emit('save', payload);
      }

      return () => {
        const VBtn = resolveComponent('VBtn');
        const VCardActions = resolveComponent('VCardActions');
        const VCardText = resolveComponent('VCardText');
        const VCol = resolveComponent('VCol');
        const VDivider = resolveComponent('VDivider');
        const VForm = resolveComponent('VForm');
        const VRow = resolveComponent('VRow');
        const VSpacer = resolveComponent('VSpacer');
        const VSwitch = resolveComponent('VSwitch');
        const VTextarea = resolveComponent('VTextarea');
        const VTextField = resolveComponent('VTextField');

        const f = form.value;
        return h('div', null, [
          h(VCardText, { style: 'padding: 16px 20px;' }, () =>
            h(VForm, null, () => [
              h(VRow, null, () => [
                h(VCol, { cols: 12, md: 4 }, () =>
                  h(VSwitch, {
                    modelValue: !!f.enabled,
                    'onUpdate:modelValue': v => { f.enabled = !!v; },
                    label: '启用插件',
                    color: 'primary',
                    hideDetails: true,
                  })
                ),
                h(VCol, { cols: 12, md: 4 }, () =>
                  h(VSwitch, {
                    modelValue: !!f.notify,
                    'onUpdate:modelValue': v => { f.notify = !!v; },
                    label: '发送秒传通知',
                    color: 'primary',
                    hideDetails: true,
                  })
                ),
                h(VCol, { cols: 12, md: 4 }, () =>
                  h(VSwitch, {
                    modelValue: !!f.onlyonce,
                    'onUpdate:modelValue': v => { f.onlyonce = !!v; },
                    label: '立即运行一次',
                    color: 'primary',
                    hideDetails: true,
                  })
                ),
              ]),
              h(VRow, { class: 'mt-1' }, () => [
                h(VCol, { cols: 12 }, () =>
                  h(VTextarea, {
                    modelValue: f.cookies_115 || '',
                    'onUpdate:modelValue': v => { f.cookies_115 = v || ''; },
                    label: '115 Cookie（UID=...; CID=...; SEID=...; KID=...）',
                    rows: 2,
                    variant: 'outlined',
                    density: 'compact',
                  })
                ),
              ]),
              h(VRow, null, () => [
                h(VCol, { cols: 12, md: 6 }, () =>
                  h(VTextField, {
                    modelValue: f.source_dir || '',
                    'onUpdate:modelValue': v => { f.source_dir = v || ''; },
                    label: '硬链接待秒传目录（容器内路径）',
                    variant: 'outlined',
                    density: 'compact',
                  })
                ),
                h(VCol, { cols: 12, md: 6 }, () =>
                  h(VTextField, {
                    modelValue: f.dest_115_dir || '',
                    'onUpdate:modelValue': v => { f.dest_115_dir = v || ''; },
                    label: '115 网盘目标目录',
                    variant: 'outlined',
                    density: 'compact',
                  })
                ),
              ]),
              h(VRow, null, () => [
                h(VCol, { cols: 12, md: 3 }, () =>
                  h(VTextField, {
                    modelValue: f.fallback_after_failures,
                    'onUpdate:modelValue': v => { f.fallback_after_failures = v; },
                    label: '未命中 N 次后兜底直传',
                    type: 'number',
                    variant: 'outlined',
                    density: 'compact',
                  })
                ),
                h(VCol, { cols: 12, md: 3 }, () =>
                  h(VTextField, {
                    modelValue: f.retry_interval,
                    'onUpdate:modelValue': v => { f.retry_interval = v; },
                    label: '重试间隔（秒）',
                    type: 'number',
                    variant: 'outlined',
                    density: 'compact',
                  })
                ),
                h(VCol, { cols: 12, md: 3 }, () =>
                  h(VTextField, {
                    modelValue: f.poll_interval,
                    'onUpdate:modelValue': v => { f.poll_interval = v; },
                    label: '巡检间隔（秒）',
                    type: 'number',
                    variant: 'outlined',
                    density: 'compact',
                  })
                ),
                h(VCol, { cols: 12, md: 3 }, () =>
                  h(VSwitch, {
                    modelValue: !!f.delete_on_success,
                    'onUpdate:modelValue': v => { f.delete_on_success = !!v; },
                    label: '成功后清理硬链接',
                    color: 'primary',
                    hideDetails: true,
                  })
                ),
              ]),
              h(VRow, null, () => [
                h(VCol, { cols: 12, md: 6 }, () =>
                  h(VTextField, {
                    modelValue: f.fallback_cd2_dir || '',
                    'onUpdate:modelValue': v => { f.fallback_cd2_dir = v || ''; },
                    label: '兜底 CD2 归档目录（可选，OSS 失败时备用）',
                    placeholder: '例如 /CloudNAS/CloudDrive2/115/下载归档，留空不启用',
                    variant: 'outlined',
                    density: 'compact',
                  })
                ),
                h(VCol, { cols: 12, md: 6 }, () =>
                  h(VTextField, {
                    modelValue: f.legacy_cd2_src || '',
                    'onUpdate:modelValue': v => { f.legacy_cd2_src = v || ''; },
                    label: '旧中转清尾目录（可选）',
                    placeholder: '例如 /CloudNAS/CloudDrive2/115/MP中转，留空关闭',
                    variant: 'outlined',
                    density: 'compact',
                  })
                ),
              ]),
            ])
          ),
          h(VDivider),
          h(VCardActions, { style: 'padding: 12px 16px;' }, () => [
            h(VBtn, { variant: 'outlined', size: 'small', prependIcon: 'mdi-database-eye-outline', onClick: () => emit('switch') }, () => '查看数据'),
            h(VSpacer),
            h(VBtn, { variant: 'tonal', size: 'small', onClick: () => emit('close') }, () => '取消'),
            h(VBtn, { color: 'primary', variant: 'flat', size: 'small', onClick: handleSave }, () => '保存'),
          ]),
        ]);
      };
    },
  });
}

let pageCache = null;
let configCache = null;

const moduleMap = {
  './Page': async () => {
    if (!pageCache) pageCache = await createPageComponent();
    return () => pageCache;
  },
  './Config': async () => {
    if (!configCache) configCache = await createConfigComponent();
    return () => configCache;
  },
};

export function init(shareScope) {
  sharedScope = shareScope;
  globalThis.__federation_shared__ = globalThis.__federation_shared__ || {};
  Object.entries(shareScope || {}).forEach(([key, value]) => {
    for (const [versionKey, versionValue] of Object.entries(value || {})) {
      const scope = (versionValue && versionValue.scope) || 'default';
      globalThis.__federation_shared__[scope] = globalThis.__federation_shared__[scope] || {};
      const shared = globalThis.__federation_shared__[scope];
      (shared[key] = shared[key] || {})[versionKey] = versionValue;
    }
  });
}

export function get(module) {
  if (!moduleMap[module]) {
    throw new Error('Can not find remote module ' + module);
  }
  return moduleMap[module]();
}

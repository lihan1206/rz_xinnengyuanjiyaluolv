<template>
  <div class="page-shell">
    <header class="hero">
      <h1>新能源挤压机裸铝扁线视觉检测系统</h1>
      <p>覆盖检测执行、告警追踪、日报统计、账号管理与系统参数查看</p>
    </header>

    <template v-if="activeMenu === 'dashboard'">
      <main class="main-grid">
        <section class="panel">
          <h2>检测控制台</h2>
          <div class="controls">
            <el-upload :auto-upload="false" :show-file-list="true" :limit="1" :on-change="onFileChange">
              <el-button type="primary">选择检测图片</el-button>
            </el-upload>
            <el-form :inline="true">
              <el-form-item label="标定系数(mm/像素)">
                <el-input-number v-model="mmPerPixel" :min="0.001" :max="10" :step="0.01" :precision="3" />
              </el-form-item>
            </el-form>
            <div class="action-row">
              <el-button type="success" :loading="submitLoading" @click="runUploadInspect">上传图像检测</el-button>
              <el-button type="warning" :loading="cameraLoading" @click="runCameraInspect">相机抓拍检测</el-button>
            </div>
          </div>

          <div v-if="latest" class="latest-card">
            <h3>最新检测结果</h3>
            <el-tag :type="latest.is_pass ? 'success' : 'danger'">{{ latest.is_pass ? "合格" : "不合格" }}</el-tag>
            <p>缺陷类型：{{ latest.defect_type }}</p>
            <p>缺陷数量：{{ latest.defect_count }}</p>
            <p>尺寸：{{ latest.width_mm }} mm × {{ latest.height_mm }} mm</p>
            <p>告警信息：{{ latest.alarm_message }}</p>
            <div class="img-row">
              <img v-if="latest.image_url" :src="latest.image_url" alt="原图" />
              <img v-if="latest.annotated_image_url" :src="latest.annotated_image_url" alt="标注图" />
            </div>
          </div>
        </section>

        <section class="panel">
          <h2>质量统计</h2>
          <el-skeleton :rows="4" animated :loading="statsLoading">
            <template #default>
              <div class="stats-grid">
                <div class="stat-item">
                  <span>总检测数</span>
                  <strong>{{ stats.total_count }}</strong>
                </div>
                <div class="stat-item">
                  <span>合格数</span>
                  <strong>{{ stats.pass_count }}</strong>
                </div>
                <div class="stat-item">
                  <span>不合格数</span>
                  <strong>{{ stats.fail_count }}</strong>
                </div>
                <div class="stat-item">
                  <span>缺陷率</span>
                  <strong>{{ stats.defect_rate }}%</strong>
                </div>
              </div>
            </template>
          </el-skeleton>
        </section>
      </main>
    </template>

    <section v-if="activeMenu === 'history'" class="panel table-panel">
      <div class="table-toolbar">
        <h2>历史记录</h2>
        <el-date-picker
          v-model="dateRange"
          type="datetimerange"
          range-separator="至"
          start-placeholder="开始时间"
          end-placeholder="结束时间"
          value-format="YYYY-MM-DDTHH:mm:ss"
        />
        <el-button @click="loadRecords">查询</el-button>
      </div>
      <el-skeleton :loading="tableLoading" animated :rows="6">
        <template #default>
          <el-table :data="records" style="width: 100%">
            <el-table-column prop="id" label="编号" width="80" />
            <el-table-column prop="source" label="来源" width="100" />
            <el-table-column prop="defect_type" label="缺陷类型" width="160" />
            <el-table-column prop="defect_count" label="数量" width="90" />
            <el-table-column prop="width_mm" label="宽度(mm)" width="110" />
            <el-table-column prop="height_mm" label="高度(mm)" width="110" />
            <el-table-column prop="alarm_message" label="告警信息" min-width="220" />
            <el-table-column prop="created_at" label="检测时间" min-width="180" />
            <el-table-column label="操作" width="140" fixed="right">
              <template #default="{ row }">
                <el-popconfirm
                  title="确认删除这条检测记录吗？"
                  confirm-button-text="确认删除"
                  cancel-button-text="取消"
                  confirm-button-type="danger"
                  icon-color="#f56c6c"
                  @confirm="removeRecord(row.id)"
                >
                  <template #reference>
                    <el-button type="danger" text>删除</el-button>
                  </template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>
          <div class="pager">
            <el-pagination
              background
              layout="prev, pager, next, jumper, total"
              :total="total"
              :page-size="pageSize"
              :current-page="page"
              @current-change="onPageChange"
            />
          </div>
        </template>
      </el-skeleton>
    </section>

    <section v-if="activeMenu === 'alarms'" class="panel table-panel">
      <div class="table-toolbar">
        <h2>告警中心</h2>
        <el-button @click="loadAlarms">刷新</el-button>
      </div>
      <el-table :data="alarms" style="width: 100%">
        <el-table-column prop="id" label="记录编号" width="100" />
        <el-table-column prop="defect_type" label="缺陷类型" width="160" />
        <el-table-column prop="defect_level" label="等级" width="100" />
        <el-table-column prop="alarm_message" label="告警内容" min-width="260" />
        <el-table-column prop="created_at" label="触发时间" min-width="180" />
      </el-table>
    </section>

    <section v-if="activeMenu === 'reports'" class="panel table-panel">
      <div class="table-toolbar">
        <h2>日报报表（近7天）</h2>
        <el-button @click="loadReports">刷新</el-button>
      </div>
      <el-table :data="reports" style="width: 100%">
        <el-table-column prop="day" label="日期" width="140" />
        <el-table-column prop="total_count" label="总检测数" width="130" />
        <el-table-column prop="pass_count" label="合格数" width="120" />
        <el-table-column prop="fail_count" label="不合格数" width="120" />
        <el-table-column label="缺陷率" min-width="220">
          <template #default="{ row }">
            <el-progress :percentage="row.defect_rate" :color="row.defect_rate > 10 ? '#f56c6c' : '#67c23a'" />
          </template>
        </el-table-column>
      </el-table>
    </section>

    <section v-if="activeMenu === 'users'" class="panel table-panel">
      <div class="table-toolbar">
        <h2>账号管理</h2>
        <el-button type="primary" @click="openCreateUserDialog">新增账号</el-button>
        <el-button @click="loadUsers">刷新</el-button>
      </div>
      <el-table :data="users" style="width: 100%">
        <el-table-column prop="id" label="用户ID" width="100" />
        <el-table-column prop="username" label="用户名" width="180" />
        <el-table-column prop="display_name" label="显示名称" width="200" />
        <el-table-column prop="created_at" label="创建时间" min-width="220" />
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text @click="openEditUserDialog(row)">编辑</el-button>
            <el-popconfirm
              title="确认删除该账号吗？"
              confirm-button-text="确认删除"
              cancel-button-text="取消"
              confirm-button-type="danger"
              @confirm="removeUser(row.id)"
            >
              <template #reference>
                <el-button type="danger" text>删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </section>

    <section v-if="activeMenu === 'settings'" class="panel">
      <h2>系统设置（只读）</h2>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="宽度下限(mm)">{{ systemConfig.width_min_mm }}</el-descriptions-item>
        <el-descriptions-item label="宽度上限(mm)">{{ systemConfig.width_max_mm }}</el-descriptions-item>
        <el-descriptions-item label="高度下限(mm)">{{ systemConfig.height_min_mm }}</el-descriptions-item>
        <el-descriptions-item label="高度上限(mm)">{{ systemConfig.height_max_mm }}</el-descriptions-item>
        <el-descriptions-item label="缺陷面积阈值">{{ systemConfig.defect_area_threshold }}</el-descriptions-item>
        <el-descriptions-item label="默认标定系数">{{ systemConfig.mm_per_pixel_default }}</el-descriptions-item>
      </el-descriptions>
    </section>

    <el-dialog
      v-model="userDialogVisible"
      :title="userDialogMode === 'create' ? '新增账号' : '编辑账号'"
      width="480px"
      destroy-on-close
    >
      <el-form label-position="top">
        <el-form-item label="用户名">
          <el-input v-model="userForm.username" :disabled="userDialogMode === 'edit'" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item :label="userDialogMode === 'create' ? '密码' : '新密码（可选）'">
          <el-input
            v-model="userForm.password"
            type="password"
            show-password
            :placeholder="userDialogMode === 'create' ? '请输入密码' : '留空表示不修改密码'"
          />
        </el-form-item>
        <el-form-item label="显示名称">
          <el-input v-model="userForm.display_name" placeholder="请输入显示名称" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="userDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="userSaving" @click="submitUserForm">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import dayjs from "dayjs";
import { ElMessage, ElNotification } from "element-plus";
import { onMounted, reactive, ref, watch } from "vue";
import * as yup from "yup";

import api from "../api/client";

const mmSchema = yup.number().required().moreThan(0, "标定系数必须大于0");
const createUserSchema = yup.object({
  username: yup.string().required("请输入用户名").min(3, "用户名至少3位"),
  password: yup.string().required("请输入密码").min(6, "密码至少6位"),
  display_name: yup.string().required("请输入显示名称").min(2, "显示名称至少2位")
});
const updateUserSchema = yup.object({
  display_name: yup.string().required("请输入显示名称").min(2, "显示名称至少2位"),
  password: yup.string().nullable().notRequired().test("pwd-len", "密码至少6位", (val) => !val || val.length >= 6)
});

const selectedFile = ref(null);
const mmPerPixel = ref(0.1);
const submitLoading = ref(false);
const cameraLoading = ref(false);
const statsLoading = ref(false);
const tableLoading = ref(false);
const latest = ref(null);
const dateRange = ref([]);
const records = ref([]);
const alarms = ref([]);
const reports = ref([]);
const users = ref([]);
const userDialogVisible = ref(false);
const userDialogMode = ref("create");
const userSaving = ref(false);
const editingUserId = ref(null);
const userForm = reactive({
  username: "",
  password: "",
  display_name: ""
});
const total = ref(0);
const page = ref(1);
const pageSize = ref(10);
const stats = ref({
  total_count: 0,
  pass_count: 0,
  fail_count: 0,
  defect_rate: 0
});
const systemConfig = ref({
  width_min_mm: 0,
  width_max_mm: 0,
  height_min_mm: 0,
  height_max_mm: 0,
  defect_area_threshold: 0,
  mm_per_pixel_default: 0
});

const props = defineProps({
  activeMenu: {
    type: String,
    default: "dashboard"
  }
});

const onFileChange = (file) => {
  selectedFile.value = file.raw || null;
};

const handleApiError = (error, title = "请求失败") => {
  const detail = error?.response?.data?.detail || "请稍后重试";
  ElNotification({ title, message: detail, type: "error" });
};

const runUploadInspect = async () => {
  try {
    await mmSchema.validate(mmPerPixel.value);
  } catch (err) {
    ElMessage.error(err.message);
    return;
  }
  if (!selectedFile.value) {
    ElMessage.warning("请先选择一张图片");
    return;
  }
  submitLoading.value = true;
  try {
    const formData = new FormData();
    formData.append("file", selectedFile.value);
    const res = await api.post(`/inspect/upload?mm_per_pixel=${mmPerPixel.value}`, formData, {
      headers: { "Content-Type": "multipart/form-data" }
    });
    latest.value = res.data;
    ElMessage.success("图像检测完成");
    await Promise.all([loadRecords(), loadStats(), loadAlarms(), loadReports()]);
  } catch (error) {
    handleApiError(error, "上传检测失败");
  } finally {
    submitLoading.value = false;
  }
};

const runCameraInspect = async () => {
  try {
    await mmSchema.validate(mmPerPixel.value);
  } catch (err) {
    ElMessage.error(err.message);
    return;
  }
  cameraLoading.value = true;
  try {
    const res = await api.post(`/inspect/camera?mm_per_pixel=${mmPerPixel.value}`);
    latest.value = res.data;
    ElMessage.success("相机检测完成");
    await Promise.all([loadRecords(), loadStats(), loadAlarms(), loadReports()]);
  } catch (error) {
    handleApiError(error, "相机检测失败");
  } finally {
    cameraLoading.value = false;
  }
};

const loadStats = async () => {
  statsLoading.value = true;
  try {
    const res = await api.get("/stats");
    stats.value = res.data;
  } catch (error) {
    handleApiError(error, "统计加载失败");
  } finally {
    statsLoading.value = false;
  }
};

const loadRecords = async () => {
  tableLoading.value = true;
  try {
    const params = { page: page.value, page_size: pageSize.value };
    if (dateRange.value?.length === 2) {
      params.start_time = dayjs(dateRange.value[0]).toISOString();
      params.end_time = dayjs(dateRange.value[1]).toISOString();
    }
    const res = await api.get("/inspections", { params });
    records.value = res.data.items;
    total.value = res.data.total;
  } catch (error) {
    handleApiError(error, "历史记录加载失败");
  } finally {
    tableLoading.value = false;
  }
};

const loadAlarms = async () => {
  try {
    const res = await api.get("/alarms/recent");
    alarms.value = res.data;
  } catch (error) {
    handleApiError(error, "告警加载失败");
  }
};

const loadReports = async () => {
  try {
    const res = await api.get("/reports/daily");
    reports.value = res.data;
  } catch (error) {
    handleApiError(error, "日报加载失败");
  }
};

const loadUsers = async () => {
  try {
    const res = await api.get("/users");
    users.value = res.data;
  } catch (error) {
    handleApiError(error, "账号加载失败");
  }
};

const resetUserForm = () => {
  userForm.username = "";
  userForm.password = "";
  userForm.display_name = "";
  editingUserId.value = null;
};

const openCreateUserDialog = () => {
  userDialogMode.value = "create";
  resetUserForm();
  userDialogVisible.value = true;
};

const openEditUserDialog = (row) => {
  userDialogMode.value = "edit";
  editingUserId.value = row.id;
  userForm.username = row.username;
  userForm.password = "";
  userForm.display_name = row.display_name;
  userDialogVisible.value = true;
};

const submitUserForm = async () => {
  try {
    if (userDialogMode.value === "create") {
      await createUserSchema.validate(userForm);
    } else {
      await updateUserSchema.validate({
        display_name: userForm.display_name,
        password: userForm.password || null
      });
    }
  } catch (error) {
    ElMessage.error(error.message);
    return;
  }

  userSaving.value = true;
  try {
    if (userDialogMode.value === "create") {
      await api.post("/users", {
        username: userForm.username,
        password: userForm.password,
        display_name: userForm.display_name
      });
      ElMessage.success("账号创建成功");
    } else {
      await api.put(`/users/${editingUserId.value}`, {
        display_name: userForm.display_name,
        password: userForm.password || null
      });
      ElMessage.success("账号更新成功");
    }
    userDialogVisible.value = false;
    await loadUsers();
  } catch (error) {
    handleApiError(error, "账号保存失败");
  } finally {
    userSaving.value = false;
  }
};

const removeUser = async (id) => {
  try {
    await api.delete(`/users/${id}`);
    ElMessage.success("账号已删除");
    await loadUsers();
  } catch (error) {
    handleApiError(error, "账号删除失败");
  }
};

const loadSystemConfig = async () => {
  try {
    const res = await api.get("/system/config");
    systemConfig.value = res.data;
  } catch (error) {
    handleApiError(error, "系统设置加载失败");
  }
};

const removeRecord = async (id) => {
  try {
    await api.delete(`/inspections/${id}`);
    ElMessage.success("记录已删除");
    await Promise.all([loadRecords(), loadStats(), loadAlarms(), loadReports()]);
  } catch (error) {
    handleApiError(error, "删除失败");
  }
};

const onPageChange = async (nextPage) => {
  page.value = nextPage;
  await loadRecords();
};

watch(
  () => props.activeMenu,
  (menu) => {
    if (menu === "history") loadRecords();
    if (menu === "alarms") loadAlarms();
    if (menu === "reports") loadReports();
    if (menu === "users") loadUsers();
    if (menu === "settings") loadSystemConfig();
  },
  { immediate: true }
);

onMounted(() => {
  loadStats();
  loadRecords();
  loadAlarms();
  loadReports();
  loadUsers();
  loadSystemConfig();
});
</script>

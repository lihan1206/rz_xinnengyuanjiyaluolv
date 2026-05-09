<template>
  <el-container class="layout-shell">
    <el-aside width="220px" class="sidebar">
      <div class="logo">新能源挤压机裸铝扁线视觉检测系统</div>
      <el-menu :default-active="activeMenu" class="menu" @select="onSelect">
        <el-sub-menu index="detect">
          <template #title>检测管理</template>
          <el-menu-item index="dashboard">检测总览</el-menu-item>
          <el-menu-item index="history">历史记录</el-menu-item>
          <el-menu-item index="alarms">告警中心</el-menu-item>
        </el-sub-menu>
        <el-sub-menu index="report">
          <template #title>统计分析</template>
          <el-menu-item index="reports">日报报表</el-menu-item>
        </el-sub-menu>
        <el-sub-menu index="system">
          <template #title>系统管理</template>
          <el-menu-item index="users">账号管理</el-menu-item>
          <el-menu-item index="settings">系统设置</el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="topbar">
        <div>欢迎，{{ user.display_name }}</div>
        <el-button type="danger" plain @click="$emit('logout')">退出登录</el-button>
      </el-header>
      <el-main class="content">
        <slot />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
const props = defineProps({
  activeMenu: {
    type: String,
    required: true
  },
  user: {
    type: Object,
    required: true
  }
});

const emit = defineEmits(["change-menu", "logout"]);

const onSelect = (key) => {
  emit("change-menu", key);
};
</script>

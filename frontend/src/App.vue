<template>
  <ErrorBoundary>
    <LoginPage v-if="!authUser" @login-success="onLoginSuccess" />
    <MainLayout
      v-else
      :user="authUser"
      :active-menu="activeMenu"
      @change-menu="activeMenu = $event"
      @logout="logout"
    >
      <Dashboard :active-menu="activeMenu" />
    </MainLayout>
  </ErrorBoundary>
</template>

<script setup>
import { ref } from "vue";

import Dashboard from "./views/Dashboard.vue";
import ErrorBoundary from "./components/ErrorBoundary.vue";
import LoginPage from "./components/LoginPage.vue";
import MainLayout from "./components/MainLayout.vue";

const authUser = ref(JSON.parse(localStorage.getItem("auth_user") || "null"));
const activeMenu = ref("dashboard");

const onLoginSuccess = (payload) => {
  authUser.value = payload;
  localStorage.setItem("auth_user", JSON.stringify(payload));
};

const logout = () => {
  authUser.value = null;
  localStorage.removeItem("auth_user");
};
</script>

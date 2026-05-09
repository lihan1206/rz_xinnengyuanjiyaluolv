<template>
  <div class="login-wrap">
    <div class="login-card">
      <h1>新能源挤压机裸铝扁线视觉检测系统</h1>
      <p>请输入账号密码登录系统</p>
      <el-form :model="form" label-position="top">
        <el-form-item label="用户名">
          <el-input v-model="form.username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" show-password placeholder="请输入密码" />
        </el-form-item>
        <el-button type="primary" :loading="loading" @click="submit" class="login-btn">登录</el-button>
      </el-form>
      <div class="tips">测试账号：admin / 123456</div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from "vue";
import { ElMessage } from "element-plus";
import * as yup from "yup";

import api from "../api/client";

const emit = defineEmits(["login-success"]);

const loading = ref(false);
const form = reactive({
  username: "",
  password: ""
});

const schema = yup.object({
  username: yup.string().required("请输入用户名"),
  password: yup.string().required("请输入密码").min(6, "密码至少6位")
});

const submit = async () => {
  try {
    await schema.validate(form);
  } catch (error) {
    ElMessage.error(error.message);
    return;
  }

  loading.value = true;
  try {
    const res = await api.post("/auth/login", {
      username: form.username,
      password: form.password
    });
    emit("login-success", res.data);
    ElMessage.success("登录成功");
  } catch (error) {
    const detail = error?.response?.data?.detail || "登录失败，请稍后重试";
    ElMessage.error(detail);
  } finally {
    loading.value = false;
  }
};
</script>

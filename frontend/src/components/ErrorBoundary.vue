<template>
  <div>
    <slot v-if="!hasError"></slot>
    <el-result
      v-else
      icon="error"
      title="页面发生异常"
      sub-title="系统已捕获错误，请刷新页面或联系管理员。"
    >
      <template #extra>
        <el-button type="primary" @click="recover">重新加载页面</el-button>
      </template>
    </el-result>
  </div>
</template>

<script setup>
import { onErrorCaptured, ref } from "vue";

const hasError = ref(false);

onErrorCaptured(() => {
  hasError.value = true;
  return false;
});

const recover = () => {
  window.location.reload();
};
</script>

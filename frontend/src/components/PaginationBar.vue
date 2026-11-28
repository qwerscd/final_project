<template>
  <div class="pagination-bar">
    <span class="pagination-bar__total">{{ total }} records</span>
    <el-pagination
      background
      layout="prev, pager, next, sizes"
      :total="total"
      :current-page="page"
      :page-size="size"
      :page-sizes="[10, 20, 50]"
      @current-change="$emit('update:page', $event)"
      @size-change="$emit('update:size', $event)"
    />
  </div>
</template>

<script setup>
defineProps({
  total: { type: Number, default: 0 },
  page: { type: Number, default: 1 },
  size: { type: Number, default: 10 },
})

defineEmits(['update:page', 'update:size'])
</script>

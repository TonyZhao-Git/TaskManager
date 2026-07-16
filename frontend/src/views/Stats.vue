<template>
  <div class="stats-page page-container">
    <h2 class="page-title">数据统计</h2>

    <!-- 概览卡片 -->
    <el-row :gutter="16" class="stat-cards">
      <el-col :xs="12" :sm="6" v-for="stat in statCards" :key="stat.label">
        <div class="card stat-card" :style="{ borderTop: `3px solid ${stat.color}` }">
          <div class="stat-value" :style="{ color: stat.color }">{{ stat.value }}</div>
          <div class="stat-label">{{ stat.label }}</div>
        </div>
      </el-col>
    </el-row>

    <!-- 趋势图 -->
    <div class="card">
      <div class="chart-header">
        <h3>任务完成趋势</h3>
        <el-radio-group v-model="trendPeriod" @change="fetchTrend">
          <el-radio-button value="week">周</el-radio-button>
          <el-radio-button value="month">月</el-radio-button>
          <el-radio-button value="quarter">季度</el-radio-button>
        </el-radio-group>
      </div>
      <v-chart :option="trendOption" style="height: 350px" autoresize />
    </div>

    <!-- 每日统计图 -->
    <div class="card">
      <div class="chart-header">
        <h3>每日任务统计</h3>
        <el-select v-model="dailyDays" @change="fetchDaily" style="width: 120px">
          <el-option label="最近7天" :value="7" />
          <el-option label="最近30天" :value="30" />
          <el-option label="最近90天" :value="90" />
        </el-select>
      </div>
      <v-chart :option="dailyOption" style="height: 350px" autoresize />
    </div>

    <!-- 优先级分布 -->
    <div class="card">
      <h3 class="section-title">优先级分布</h3>
      <v-chart :option="priorityOption" style="height: 300px" autoresize />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, PieChart, BarChart } from 'echarts/charts'
import {
  TitleComponent, TooltipComponent, LegendComponent,
  GridComponent
} from 'echarts/components'
import api from '@/utils/api'

use([CanvasRenderer, LineChart, PieChart, BarChart, TitleComponent, TooltipComponent, LegendComponent, GridComponent])

const overview = ref({})
const trendData = ref([])
const dailyData = ref([])
const trendPeriod = ref('week')
const dailyDays = ref(30)

const statCards = computed(() => [
  { label: '总任务数', value: overview.value.total_tasks || 0, color: '#409eff' },
  { label: '总工时', value: `${overview.value.total_work_hours || 0}h`, color: '#67c23a' },
  { label: '完成率', value: overview.value.total_tasks ? Math.round((overview.value.completed_tasks / overview.value.total_tasks) * 100) + '%' : '0%', color: '#e6a23c' },
  { label: '逾期任务', value: overview.value.overdue_tasks || 0, color: '#f56c6c' }
])

const trendOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  legend: { data: ['完成节点数', '工时'] },
  grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
  xAxis: {
    type: 'category',
    data: trendData.value.map(d => d.date.slice(5)),
    boundaryGap: false
  },
  yAxis: [
    { type: 'value', name: '完成数' },
    { type: 'value', name: '工时(h)' }
  ],
  series: [
    {
      name: '完成节点数',
      type: 'line',
      data: trendData.value.map(d => d.completed),
      smooth: true,
      areaStyle: { opacity: 0.1 },
      itemStyle: { color: '#409eff' }
    },
    {
      name: '工时',
      type: 'line',
      yAxisIndex: 1,
      data: trendData.value.map(d => d.work_hours),
      smooth: true,
      areaStyle: { opacity: 0.1 },
      itemStyle: { color: '#67c23a' }
    }
  ]
}))

const dailyOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  legend: { data: ['创建任务', '完成节点'] },
  grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
  xAxis: {
    type: 'category',
    data: dailyData.value.map(d => d.date.slice(5))
  },
  yAxis: { type: 'value' },
  series: [
    {
      name: '创建任务',
      type: 'bar',
      data: dailyData.value.map(d => d.created),
      itemStyle: { color: '#409eff' }
    },
    {
      name: '完成节点',
      type: 'bar',
      data: dailyData.value.map(d => d.completed),
      itemStyle: { color: '#67c23a' }
    }
  ]
}))

const priorityOption = computed(() => {
  const stats = overview.value.priority_stats || {}
  const data = [
    { name: '紧急', value: stats.urgent || 0, itemStyle: { color: '#f56c6c' } },
    { name: '高', value: stats.high || 0, itemStyle: { color: '#e6a23c' } },
    { name: '中', value: stats.medium || 0, itemStyle: { color: '#409eff' } },
    { name: '低', value: stats.low || 0, itemStyle: { color: '#909399' } }
  ].filter(d => d.value > 0)

  return {
    tooltip: { trigger: 'item' },
    legend: { bottom: 0 },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      avoidLabelOverlap: false,
      label: { show: true, formatter: '{b}: {c}' },
      data
    }]
  }
})

async function fetchOverview() {
  const data = await api.get('/stats/overview')
  overview.value = data.data
}

async function fetchTrend() {
  const data = await api.get('/stats/trend', { params: { period: trendPeriod.value } })
  trendData.value = data.data
}

async function fetchDaily() {
  const data = await api.get('/stats/daily', { params: { days: dailyDays.value } })
  dailyData.value = data.data
}

onMounted(() => {
  fetchOverview()
  fetchTrend()
  fetchDaily()
})
</script>

<style lang="scss" scoped>
.page-title {
  font-size: 22px;
  margin-bottom: 20px;
  color: #303133;
}

.stat-cards {
  margin-bottom: 20px;
}

.stat-card {
  text-align: center;
  padding: 20px 16px;

  .stat-value {
    font-size: 28px;
    font-weight: 700;
    margin-bottom: 4px;
  }

  .stat-label {
    font-size: 14px;
    color: #909399;
  }
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 12px;

  h3 {
    font-size: 16px;
    color: #303133;
  }
}

.section-title {
  font-size: 16px;
  color: #303133;
  margin-bottom: 16px;
}
</style>

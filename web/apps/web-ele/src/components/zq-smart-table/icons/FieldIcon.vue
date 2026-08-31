<script setup lang="ts">
import { FieldType } from '#/types/zq-smart-table/field'
import {
  EditPen,
  Histogram,
  Select,
  CollectionTag,
  Calendar,
  Check,
  User,
  Star,
  TrendCharts,
  Link,
  Message,
  Phone,
  Paperclip,
  Clock,
  Money,
  Odometer,
  Location,
  Avatar,
  MagicStick,
  Document,
  OfficeBuilding,
  MapLocation,
  Picture,
  Connection,
  Search,
  DataAnalysis,
} from '@element-plus/icons-vue'

defineProps<{
  type: FieldType
  size?: number
}>()
</script>

<template>
  <el-icon :size="size ?? 14" class="field-type-icon">
    <EditPen v-if="type === FieldType.Text" />
    <Histogram v-else-if="type === FieldType.Number" />
    <Select v-else-if="type === FieldType.SingleSelect" />
    <CollectionTag v-else-if="type === FieldType.MultiSelect" />
    <Calendar v-else-if="type === FieldType.Date" />
    <Check v-else-if="type === FieldType.Checkbox" />
    <User v-else-if="type === FieldType.Person || type === FieldType.User" />
    <Star v-else-if="type === FieldType.Rating" />
    <TrendCharts v-else-if="type === FieldType.Progress" />
    <Link v-else-if="type === FieldType.URL" />
    <Message v-else-if="type === FieldType.Email" />
    <Phone v-else-if="type === FieldType.Phone" />
    <Paperclip v-else-if="type === FieldType.Attachment" />
    <Money v-else-if="type === FieldType.Currency" />
    <Odometer v-else-if="type === FieldType.AutoNumber" />
    <Location v-else-if="type === FieldType.Location" />
    <Clock v-else-if="type === FieldType.CreatedTime || type === FieldType.ModifiedTime" />
    <Avatar v-else-if="type === FieldType.CreatedBy || type === FieldType.ModifiedBy" />
    <MagicStick v-else-if="type === FieldType.Formula" />
    <Document v-else-if="type === FieldType.RichText" />
    <OfficeBuilding v-else-if="type === FieldType.Department" />
    <MapLocation v-else-if="type === FieldType.Region" />
    <Picture v-else-if="type === FieldType.Image" />
    <Connection v-else-if="type === FieldType.Link" />
    <Search v-else-if="type === FieldType.Lookup" />
    <DataAnalysis v-else-if="type === FieldType.Rollup" />
    <EditPen v-else />
  </el-icon>
</template>

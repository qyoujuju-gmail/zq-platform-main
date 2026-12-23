<template>
  <view class="form-render-item" :class="itemClass">
    <!-- 容器类型：grid（移动端不渲染布局，按行或列顺序渲染子组件） -->
    <template v-if="item.type === 'grid'">
      <!-- 默认按行渲染 -->
      <template v-if="!item.mobileOptions?.renderByColumn">
        <template v-for="(row, rowIndex) in gridChildrenByRow" :key="row.child.id || rowIndex">
          <form-render-item
            v-if="isChildVisible(row.child)"
            :item="row.child"
            :model-value="formData[row.child.field]"
            :form-data="formData"
            :readonly="readonly"
            :field-permissions="fieldPermissions"
            :errors="errors"
            :is-last="row.isLast"
            @update:model-value="$emit('update:model-value', { field: row.child.field, value: $event })"
            @fill-fields="$emit('fill-fields', $event)"
            @select-item="$emit('select-item', $event)"
          />
        </template>
      </template>
      <!-- 按列渲染（可选） -->
      <template v-else>
        <template v-for="(col, colIndex) in item.columns" :key="colIndex">
          <template v-for="(child, childIndex) in col.children" :key="child.id">
            <form-render-item
              v-if="isChildVisible(child)"
              :item="child"
              :model-value="formData[child.field]"
              :form-data="formData"
              :readonly="readonly"
              :field-permissions="fieldPermissions"
              :errors="errors"
              :is-last="colIndex === item.columns.length - 1 && childIndex === col.children.length - 1"
              @update:model-value="$emit('update:model-value', { field: child.field, value: $event })"
              @fill-fields="$emit('fill-fields', $event)"
              @select-item="$emit('select-item', $event)"
            />
          </template>
        </template>
      </template>
    </template>

    <!-- 容器类型：tabs -->
    <template v-else-if="item.type === 'tabs'">
      <view class="form-render-item__tabs" :class="{ 'form-render-item__tabs--nested': nested }">
        <!-- tab 导航 -->
        <zq-tabs
          v-model="activeTab"
          :tabs="tabItems"
          :type="item.props?.type === 'border-card' || item.props?.type === 'card' ? 'card' : 'line'"
        />
        <!-- tab 内容 -->
        <view class="form-render-item__tabs-content">
          <template v-for="(tab, tabIndex) in (item.items || [])" :key="tabIndex">
            <view v-show="activeTab === tabIndex" class="form-render-item__tab-pane">
              <template v-for="(child, childIndex) in (tab.children || [])" :key="child.id">
                <form-render-item
                  v-if="isChildVisible(child)"
                  :item="child"
                  :model-value="formData[child.field]"
                  :form-data="formData"
                  :readonly="readonly"
                  :field-permissions="fieldPermissions"
                  :errors="errors"
                  :nested="true"
                  :is-last="childIndex === (tab.children || []).length - 1"
                  @update:model-value="$emit('update:model-value', { field: child.field, value: $event })"
                  @fill-fields="$emit('fill-fields', $event)"
                  @select-item="$emit('select-item', $event)"
                />
              </template>
            </view>
          </template>
        </view>
      </view>
    </template>

    <!-- 容器类型：collapse 折叠面板 -->
    <template v-else-if="item.type === 'collapse'">
      <view class="form-render-item__collapse" :class="{ 'form-render-item__collapse--nested': nested }">
        <zq-collapse
          v-for="(panel, panelIndex) in (item.items || [])"
          :key="panelIndex"
          :title="panel.title || panel.label || ''"
          :expanded="isCollapseExpanded(panelIndex)"
          :border="panelIndex < (item.items || []).length - 1"
          @update:expanded="handleCollapseToggle(panelIndex, $event)"
        >
          <view class="form-render-item__collapse-pane">
            <template v-for="(child, childIndex) in (panel.children || [])" :key="child.id">
              <form-render-item
                v-if="isChildVisible(child)"
                :item="child"
                :model-value="formData[child.field]"
                :form-data="formData"
                :readonly="readonly"
                :field-permissions="fieldPermissions"
                :errors="errors"
                :nested="true"
                :is-last="childIndex === (panel.children || []).length - 1"
                @update:model-value="$emit('update:model-value', { field: child.field, value: $event })"
                @fill-fields="$emit('fill-fields', $event)"
                @select-item="$emit('select-item', $event)"
              />
            </template>
          </view>
        </zq-collapse>
      </view>
    </template>

    <!-- 容器类型：steps 步骤条 -->
    <template v-else-if="item.type === 'steps'">
      <view class="form-render-item__steps" :class="{ 'form-render-item__steps--nested': nested }">
        <!-- 步骤条导航 -->
        <zq-steps
          :steps="stepItems"
          :active="activeStep"
          :direction="item.props?.direction || 'horizontal'"
        />
        <!-- 步骤内容 -->
        <view class="form-render-item__steps-content">
          <template v-for="(step, stepIndex) in (item.items || [])" :key="stepIndex">
            <view v-show="activeStep === stepIndex" class="form-render-item__step-pane">
              <template v-for="(child, childIndex) in (step.children || [])" :key="child.id">
                <form-render-item
                  v-if="isChildVisible(child)"
                  :item="child"
                  :model-value="formData[child.field]"
                  :form-data="formData"
                  :readonly="readonly"
                  :field-permissions="fieldPermissions"
                  :errors="errors"
                  :nested="true"
                  :is-last="childIndex === (step.children || []).length - 1"
                  @update:model-value="$emit('update:model-value', { field: child.field, value: $event })"
                  @fill-fields="$emit('fill-fields', $event)"
                  @select-item="$emit('select-item', $event)"
                />
              </template>
            </view>
          </template>
        </view>
        <!-- 上一步 / 下一步按钮 -->
        <view v-if="!isReadonly" class="form-render-item__steps-footer">
          <zq-button
            v-if="activeStep > 0"
            type="default"
            size="small"
            plain
            :text="t('form.prevStep')"
            icon="chevron-left"
            @click="handleStepsPrev"
          />
          <view class="form-render-item__steps-footer-spacer" />
          <zq-button
            v-if="showStepsNextButton"
            type="primary"
            size="small"
            :text="t('form.nextStep')"
            icon="chevron-right"
            @click="handleStepsNext"
          />
        </view>
      </view>
    </template>

    <!-- 布局/装饰组件：移动端不渲染 -->
    <template v-else-if="isLayoutComponent">
      <!-- 跳过：divider, spacer, text, html 等纯布局/装饰组件 -->
    </template>

    <!-- 标题组件 -->
    <template v-else-if="item.type === 'title'">
      <view class="form-render-item__form-title" :class="[`form-render-item__form-title--${item.props?.theme || 'primary'}`]">
        <view v-if="item.props?.showBar" class="form-render-item__form-title-bar" />
        <text class="form-render-item__form-title-text">{{ item.props?.text || item.label }}</text>
      </view>
    </template>

    <!-- 警告提示组件 -->
    <template v-else-if="item.type === 'alert'">
      <view class="form-render-item__alert" :class="[`form-render-item__alert--${item.props?.type || 'info'}`]">
        <view v-if="item.props?.showIcon !== false" class="form-render-item__alert-icon">
          <zq-icon :name="getAlertIcon(item.props?.type)" :size="18" :color="getAlertColor(item.props?.type)" />
        </view>
        <view class="form-render-item__alert-content">
          <text class="form-render-item__alert-title" :style="{ color: getAlertColor(item.props?.type) }">{{ item.props?.title || item.label }}</text>
          <text v-if="item.props?.description" class="form-render-item__alert-desc">{{ item.props?.description }}</text>
        </view>
      </view>
    </template>

    <!-- 输入框（如果值是数组则显示为文本） -->
    <template v-else-if="item.type === 'input'">
      <zq-cell
        v-if="Array.isArray(modelValue)"
        :title="item.label"
        :value="modelValue.length ? `${modelValue.length} 项` : ''"
        :border="showBorder"
      />
      <zq-input
        v-else
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :disabled="isDisabled"
        :readonly="isReadonly"
        :required="isRequired"
        :clearable="!isReadonly"
        :error="hasError"
        :error-message="errorMessage"
        :maxlength="item.props?.maxlength || -1"
        :type="item.props?.inputType || 'text'"
        :password="item.props?.password"
        @update:model-value="handleChange"
      />
    </template>

    <!-- 数字输入 -->
    <template v-else-if="item.type === 'number' || item.type === 'input-number'">
      <view class="form-render-item__number">
        <zq-cell :title="item.label" center :border="showBorder">
          <template #default>
            <zq-stepper
              :model-value="Number(modelValue) || 0"
              :min="item.props?.min ?? 0"
              :max="item.props?.max ?? Infinity"
              :step="item.props?.step || 1"
              :disabled="isDisabled || isReadonly"
              @update:model-value="handleChange"
            />
          </template>
        </zq-cell>
      </view>
    </template>

    <!-- 多行文本 -->
    <template v-else-if="item.type === 'textarea'">
      <view class="form-render-item__textarea">
        <zq-textarea
          :model-value="modelValue"
          :label="showLabel ? item.label : ''"
          :placeholder="getPlaceholder(item)"
          :disabled="isDisabled"
          :readonly="isReadonly"
          :required="isRequired"
          :maxlength="item.props?.maxlength || 500"
          :show-word-limit="item.props?.showWordLimit"
          :auto-height="item.props?.autoHeight"
          :error="hasError"
          :error-message="errorMessage"
          @update:model-value="handleChange"
        />
      </view>
    </template>

    <!-- 开关 -->
    <template v-else-if="item.type === 'switch'">
      <view class="form-render-item__switch">
        <zq-cell :title="item.label" center :border="showBorder">
          <template #default>
            <zq-switch
              :model-value="modelValue"
              :disabled="isDisabled || isReadonly"
              size="small"
              @update:model-value="handleChange"
            />
          </template>
        </zq-cell>
      </view>
    </template>

    <!-- 单选 -->
    <template v-else-if="item.type === 'radio'">
      <view class="form-render-item__radio">
        <view v-if="showLabel" class="form-render-item__label">
          <text v-if="isRequired" class="form-render-item__required">*</text>
          <text>{{ item.label }}</text>
        </view>
        <view class="form-render-item__radio-group">
          <zq-radio
            v-for="opt in getOptions(item)"
            :key="opt.value"
            :model-value="modelValue"
            :name="opt.value"
            :label="opt.label"
            :disabled="isDisabled || isReadonly"
            @update:model-value="handleChange"
          />
        </view>
        <view v-if="hasError" class="form-render-item__error">
          <text>{{ errorMessage }}</text>
        </view>
      </view>
    </template>

    <!-- 多选 -->
    <template v-else-if="item.type === 'checkbox'">
      <view class="form-render-item__checkbox">
        <view v-if="showLabel" class="form-render-item__label">
          <text v-if="isRequired" class="form-render-item__required">*</text>
          <text>{{ item.label }}</text>
        </view>
        <view class="form-render-item__checkbox-group">
          <zq-checkbox
            v-for="opt in getOptions(item)"
            :key="opt.value"
            :model-value="isChecked(opt.value)"
            :label="opt.label"
            :disabled="isDisabled || isReadonly"
            @update:model-value="handleCheckboxChange(opt.value, $event)"
          />
        </view>
        <view v-if="hasError" class="form-render-item__error">
          <text>{{ errorMessage }}</text>
        </view>
      </view>
    </template>

    <!-- 评分 -->
    <template v-else-if="item.type === 'rate'">
      <view class="form-render-item__rate">
        <zq-cell :title="item.label" center :border="showBorder">
          <template #default>
            <zq-rate
              :model-value="modelValue || 0"
              :count="item.props?.count || 5"
              :readonly="isReadonly"
              :disabled="isDisabled"
              @update:model-value="handleChange"
            />
          </template>
        </zq-cell>
      </view>
    </template>

    <!-- 滑块 -->
    <template v-else-if="item.type === 'slider'">
      <view class="form-render-item__slider">
        <view v-if="showLabel" class="form-render-item__label">
          <text>{{ item.label }}</text>
        </view>
        <view class="form-render-item__slider-body">
          <zq-slider
            :model-value="modelValue || 0"
            :min="item.props?.min || 0"
            :max="item.props?.max || 100"
            :step="item.props?.step || 1"
            :disabled="isDisabled || isReadonly"
            @update:model-value="handleChange"
          />
        </view>
      </view>
    </template>

    <!-- 按选项自动行：驱动列只读展示（非卡片模式或备用） -->
    <template v-else-if="isAutoRowsDriverColumn && ['select', 'radio', 'checkbox'].includes(item.type)">
      <zq-cell
        :title="showLabel ? item.label : autoRowsDriverDisplayLabel || item.label || '-'"
        :value="showLabel ? (autoRowsDriverDisplayLabel || '-') : ''"
        :required="isRequired"
        :border="showBorder"
      />
    </template>
    <template v-else-if="item.type === 'select'">
      <zq-selector
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :disabled="isDisabled || isReadonly"
        :readonly="isReadonly"
        :required="isRequired"
        :error="hasError"
        :error-message="errorMessage"
        :options="getOptions(item)"
        label-key="label"
        value-key="value"
        :multiple="item.props?.multiple || false"
        :filterable="item.props?.filterable || false"
        :border="showBorder"
        @update:model-value="handleChange"
      />
    </template>

    <!-- 日期选择器（date / date-picker，非 datetime 模式） -->
    <template v-else-if="(item.type === 'date-picker' || item.type === 'date') && item.props?.type !== 'datetime' && item.props?.type !== 'datetimerange'">
      <zq-date-picker
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :disabled="isDisabled || isReadonly"
        :required="isRequired"
        :error="hasError"
        :error-message="errorMessage"
        :start="getDateLimit(item, 'min') || item.props?.start || ''"
        :end="getDateLimit(item, 'max') || item.props?.end || ''"
        :format="item.props?.format || ''"
        :value-format="item.props?.valueFormat || ''"
        :border="showBorder"
        @update:model-value="handleChange"
      />
    </template>

    <!-- 日期时间选择器（date-picker 的 datetime 模式 或 current-datetime） -->
    <template v-else-if="(item.type === 'date-picker' || item.type === 'date') && (item.props?.type === 'datetime' || item.props?.type === 'datetimerange')">
      <zq-datetime-picker
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :disabled="isDisabled || isReadonly"
        :required="isRequired"
        :error="hasError"
        :error-message="errorMessage"
        :min="getDateLimit(item, 'min')"
        :max="getDateLimit(item, 'max')"
        :format="item.props?.format || ''"
        :value-format="item.props?.valueFormat || ''"
        :border="showBorder"
        @update:model-value="handleChange"
      />
    </template>

    <!-- 时间选择器 -->
    <template v-else-if="item.type === 'time-picker' || item.type === 'time'">
      <zq-time-picker
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :disabled="isDisabled || isReadonly"
        :required="isRequired"
        :error="hasError"
        :error-message="errorMessage"
        :start="item.props?.start || ''"
        :end="item.props?.end || ''"
        :border="showBorder"
        @update:model-value="handleChange"
      />
    </template>

    <!-- 图片选择器 -->
    <template v-else-if="item.type === 'image-selector'">
      <zq-image-selector
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :multiple="item.props?.multiple"
        :max-count="item.props?.maxCount || 9"
        :max-size="item.props?.maxSize || 10"
        :disabled="isDisabled"
        :readonly="isReadonly"
        :required="isRequired"
        :error="hasError"
        :error-message="errorMessage"
        :border="showBorder"
        @update:model-value="handleChange"
      />
    </template>

    <!-- 文件选择器 -->
    <template v-else-if="item.type === 'file-selector'">
      <zq-file-selector
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :multiple="item.props?.multiple"
        :limit="item.props?.limit"
        :max-count="item.props?.maxCount || 9"
        :max-size="item.props?.maxSize || 100"
        :accept="item.props?.accept"
        :source="item.props?.source || 'form'"
        :enable-file-template="item.props?.enableFileTemplate"
        :template-file-id="item.props?.templateFileId"
        :template-file-name="item.props?.templateFileName"
        :template-download-text="item.props?.templateDownloadText"
        :disabled="isDisabled"
        :readonly="isReadonly"
        :required="isRequired"
        :error="hasError"
        :error-message="errorMessage"
        :border="showBorder"
        @update:model-value="handleChange"
      />
    </template>

    <!-- AI 识别组件 -->
    <template v-else-if="item.type === 'ai-image-ocr'">
      <view class="form-render-item__ai-ocr">
        <view v-if="showLabel" class="form-render-item__label">
          <text v-if="isRequired" class="form-render-item__required">*</text>
          <text>{{ item.label }}</text>
        </view>
        <zq-ai-image-ocr
          :model-value="modelValue"
          :placeholder="getPlaceholder(item)"
          :disabled="isDisabled"
          :readonly="isReadonly"
          :max-size="item.props?.maxSize || 10"
          :ai-ocr-config="item.aiOcrConfig"
          :form-data="formData"
          :error="hasError"
          :error-message="errorMessage"
          @update:model-value="handleChange"
          @fill-fields="handleOcrFillFields"
        />
        <view v-if="hasError" class="form-render-item__error">
          <text>{{ errorMessage }}</text>
        </view>
      </view>
    </template>

    <!-- 富文本编辑器 -->
    <template v-else-if="item.type === 'rich-text'">
      <zq-rich-text
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :disabled="isDisabled"
        :readonly="isReadonly"
        :required="isRequired"
        :error="hasError"
        :error-message="errorMessage"
        :border="showBorder"
        @update:model-value="handleChange"
      />
    </template>

    <!-- 用户选择器 -->
    <template v-else-if="item.type === 'user-selector'">
      <zq-user-selector
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :multiple="item.props?.multiple"
        :disabled="isDisabled"
        :readonly="isReadonly"
        :required="isRequired"
        :border="showBorder"
        :auto-current-user="item.props?.autoCurrentUser"
        :selection-scope="item.props?.selectionScope"
        :form-data="formData"
        @update:model-value="handleChange"
        @select-item="handleSelectItem"
      />
    </template>

    <!-- 部门选择器 -->
    <template v-else-if="item.type === 'dept-selector'">
      <zq-dept-selector
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :multiple="item.props?.multiple"
        :disabled="isDisabled"
        :readonly="isReadonly"
        :required="isRequired"
        :border="showBorder"
        :auto-current-dept="item.props?.autoCurrentDept"
        :selection-scope="item.props?.selectionScope"
        :form-data="formData"
        @update:model-value="handleChange"
        @select-item="handleSelectItem"
      />
    </template>

    <!-- 岗位选择器 -->
    <template v-else-if="item.type === 'post-selector'">
      <zq-post-selector
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :multiple="item.props?.multiple"
        :disabled="isDisabled"
        :readonly="isReadonly"
        :required="isRequired"
        :border="showBorder"
        @update:model-value="handleChange"
        @select-item="handleSelectItem"
      />
    </template>

    <!-- 省市区选择器 -->
    <template v-else-if="item.type === 'region-selector'">
      <zq-region-selector
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :level="item.props?.level || 3"
        :separator="item.props?.separator || '/'"
        :disabled="isDisabled"
        :readonly="isReadonly"
        :required="isRequired"
        :border="showBorder"
        @update:model-value="handleChange"
      />
    </template>

    <!-- 级联选择器 -->
    <template v-else-if="item.type === 'cascader'">
      <zq-cascader
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :options="getOptions(item)"
        :separator="item.props?.separator || '/'"
        :check-strictly="item.props?.checkStrictly"
        :disabled="isDisabled"
        :readonly="isReadonly"
        :required="isRequired"
        :border="showBorder"
        @update:model-value="handleChange"
      />
    </template>

    <!-- 编码生成器 -->
    <template v-else-if="item.type === 'code-generator'">
      <zq-code-generator
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :prefix="item.props?.prefix || ''"
        :separator="item.props?.separator || ''"
        :generate-mode="item.props?.generateMode || 'date_seq'"
        :date-format="item.props?.dateFormat || 'YYYYMMDD'"
        :seq-length="item.props?.seqLength || 4"
        :seq-reset-rule="item.props?.seqResetRule || 'daily'"
        :random-length="item.props?.randomLength || 6"
        :custom-template="item.props?.customTemplate || ''"
        :business-type="item.props?.businessType || 'default'"
        :disabled="isDisabled"
        :readonly="isReadonly"
        :required="isRequired"
        :generate-on-mount="item.props?.generateOnMount !== false"
        :is-edit="!!formData.id"
        :error="hasError"
        :error-message="errorMessage"
        :border="showBorder"
        @update:model-value="handleChange"
      />
    </template>

    <!-- 公式计算 -->
    <template v-else-if="item.type === 'formula-input'">
      <zq-formula-input
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :formula="item.props?.formula || ''"
        :precision="item.props?.precision ?? 2"
        :show-formula="item.props?.showFormula !== false"
        :required="isRequired"
        :error="hasError"
        :error-message="errorMessage"
      />
    </template>

    <!-- 表单选择器 -->
    <template v-else-if="item.type === 'form-selector'">
      <zq-form-selector
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :form-code="item.formSelectorConfig?.formCode || ''"
        :value-field="item.formSelectorConfig?.valueField || 'id'"
        :label-field="item.formSelectorConfig?.labelField || 'name'"
        :multiple="item.props?.multiple || false"
        :dialog-title="item.props?.dialogTitle || ''"
        :display-fields="item.formSelectorConfig?.displayFields || []"
        :extra-filter-params="getFormSelectorFilterParams(item)"
        :disabled="isDisabled"
        :readonly="isReadonly"
        :required="isRequired"
        :error="hasError"
        :error-message="errorMessage"
        :border="showBorder"
        @update:model-value="handleChange"
        @select-item="handleSelectItem"
      />
    </template>

    <!-- 表格选择器 -->
    <template v-else-if="item.type === 'table-selector'">
      <view class="form-render-item__selector-card">
        <view v-if="showLabel" class="form-render-item__selector-label">
          <text v-if="isRequired" class="form-render-item__required">*</text>
          <text>{{ item.label }}</text>
        </view>
        <zq-table-selector
          :model-value="modelValue"
          :placeholder="getPlaceholder(item)"
          :data-source-type="item.dataSource?.type || 'static'"
          :options="item.options || []"
          :dict-code="item.dataSource?.dictCode || ''"
          :data-source-code="item.dataSource?.dataSourceCode || ''"
          :form-code="item.dataSource?.formCode || ''"
          :value-field="item.dataSource?.formValueField || 'value'"
          :label-field="item.dataSource?.formLabelField || 'label'"
          :multiple="item.props?.multiple || false"
          :dialog-title="item.tableSelectorConfig?.dialogTitle || ''"
          :columns="item.tableSelectorConfig?.columns || []"
          :search-fields="item.tableSelectorConfig?.searchFields || []"
          :disabled="isDisabled"
          :readonly="isReadonly"
          @update:model-value="handleChange"
          @select-item="handleSelectItem"
        />
        <view v-if="hasError && errorMessage" class="form-render-item__error">
          <text>{{ errorMessage }}</text>
        </view>
      </view>
    </template>

    <!-- 树形选择器 -->
    <template v-else-if="item.type === 'tree-select'">
      <zq-cascader
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :options="getOptions(item)"
        :check-strictly="true"
        :disabled="isDisabled"
        :readonly="isReadonly"
        :required="isRequired"
        :border="showBorder"
        @update:model-value="handleChange"
      />
    </template>

    <!-- 关联字段 -->
    <template v-else-if="item.type === 'linked-field'">
      <zq-cell
        :title="showLabel ? item.label : ''"
        :required="isRequired"
        :border="showBorder"
      >
        <template #value>
          <zq-linked-field
            :model-value="modelValue"
            :source-field="item.props?.sourceField || ''"
            :display-field="item.props?.displayField || ''"
            :form-data="formData"
            :placeholder="getPlaceholder(item)"
            :disabled="true"
            :readonly="true"
            @update:model-value="handleChange"
          />
        </template>
      </zq-cell>
    </template>

    <!-- 子表（移动端使用卡片列表） -->
    <template v-else-if="item.type === 'sub-table'">
      <view class="form-render-item__subtable">
        <view v-if="!item.hideLabel" class="form-render-item__subtable-header">
          <text class="form-render-item__subtable-title">{{ item.label }}</text>
        </view>
        <view
          class="form-render-item__subtable-list"
          :style="subTableListGridStyle"
        >
          <zq-card
            v-for="(row, rowIndex) in subTableData"
            :key="row._id || rowIndex"
            full
            class="form-render-item__subtable-card"
          >
            <template #header>
              <view
                class="form-render-item__subtable-card-header"
                @click="toggleSubTableRowCollapse(row)"
              >
                <view class="form-render-item__subtable-card-title">
                  <zq-icon
                    v-if="subTableCardCollapsible"
                    name="chevron-down"
                    :size="16"
                    color="var(--color-text-placeholder)"
                    class="form-render-item__subtable-card-chevron"
                    :class="{ 'form-render-item__subtable-card-chevron--collapsed': isSubTableRowCollapsed(row) }"
                  />
                  <zq-tag type="primary" size="small">#{{ rowIndex + 1 }}</zq-tag>
                  <text
                    v-if="isSubTableAutoRows"
                    class="form-render-item__subtable-card-driver"
                  >
                    {{ getSubTableRowDriverLabel(row) }}
                  </text>
                </view>
                <view
                  v-if="!isReadonly && !isSubTableAutoRows && subTableData.length > getSubTableMinRows(item.props || {})"
                  class="form-render-item__subtable-card-delete"
                  @click.stop="confirmRemoveSubTableRow(rowIndex)"
                >
                  <zq-icon name="trash-2" :size="18" color="var(--color-error)" />
                </view>
              </view>
            </template>
            <view
              v-show="!isSubTableRowCollapsed(row)"
              class="form-render-item__subtable-card-body"
            >
              <template v-for="child in item.children" :key="child.id">
                <form-render-item
                  v-if="
                    isSubTableChildVisible(child, row) &&
                    !(isSubTableAutoRows && child.field === autoRowsFromField)
                  "
                  :item="child"
                  :model-value="row[child.field]"
                  :form-data="row"
                  :root-form-data="rootFormData || formData"
                  :readonly="readonly"
                  :field-permissions="fieldPermissions"
                  :errors="getSubTableErrors(rowIndex)"
                  :sub-table-hide-labels="!!item.hideLabel"
                  :sub-table-item="item"
                  :sub-table-auto-row-options="
                    child.field === autoRowsFromField
                      ? subTableAutoRowOptionsCache
                      : undefined
                  "
                  @update:model-value="updateSubTableField(rowIndex, child.field, $event)"
                  @select-item="handleSubTableSelectItem(rowIndex, child.field, $event)"
                />
              </template>
            </view>
          </zq-card>
          <!-- 添加按钮（按选项自动行时隐藏） -->
          <view
            v-if="!isReadonly && !isSubTableAutoRows"
            class="form-render-item__subtable-add"
          >
            <zq-button
              type="primary"
              size="small"
              plain
              block
              icon="plus"
              @click="addSubTableRow"
            >
              {{ t('common.add') }}
            </zq-button>
          </view>
        </view>
      </view>
    </template>

    <!-- 手写签名 -->
    <template v-else-if="item.type === 'signature-pad'">
      <view class="form-render-item__signature">
        <zq-signature
          :model-value="modelValue"
          :label="showLabel ? item.label : ''"
          :placeholder="getPlaceholder(item)"
          :pen-color="item.props?.penColor || '#000000'"
          :pen-width="item.props?.penWidth || 2"
          :background-color="item.props?.backgroundColor || 'transparent'"
          :height="item.props?.height || 200"
          :disabled="isDisabled"
          :readonly="isReadonly"
          :required="isRequired"
          :error="hasError"
          :error-message="errorMessage"
          :border="false"
          @update:model-value="handleChange"
        />
      </view>
    </template>

    <!-- 二维码 -->
    <template v-else-if="item.type === 'qrcode-generator'">
      <view class="form-render-item__qrcode">
        <zq-qrcode
          :model-value="item.props?.dataSource === 'static' ? (modelValue || item.defaultValue) : modelValue"
          :label="showLabel ? item.label : ''"
          :placeholder="getPlaceholder(item)"
          :data-source="item.props?.dataSource || 'static'"
          :bound-field="item.props?.boundField"
          :formula="item.props?.formula"
          :form-data="formData"
          :qrcode-type="item.props?.qrcodeType || 'text'"
          :vcard-info="item.props?.vcardInfo"
          :wifi-info="item.props?.wifiInfo"
          :size="item.props?.size || 400"
          :error-correction-level="item.props?.errorCorrectionLevel || 'M'"
          :foreground-color="item.props?.foregroundColor || '#000000'"
          :background-color="item.props?.backgroundColor || '#FFFFFF'"
          :margin="item.props?.margin || 2"
          :show-content="item.props?.showContent || false"
          :enable-download="item.props?.enableDownload !== false"
          :enable-copy="item.props?.enableCopy !== false"
          :disabled="isDisabled"
          :readonly="isReadonly"
          :required="isRequired"
          :border="false"
          @update:model-value="handleChange"
        />
      </view>
    </template>

    <!-- 条形码 -->
    <template v-else-if="item.type === 'barcode-generator'">
      <view class="form-render-item__qrcode">
        <zq-barcode
          :model-value="item.props?.dataSource === 'static' ? (modelValue || item.defaultValue) : modelValue"
          :label="showLabel ? item.label : ''"
          :placeholder="getPlaceholder(item)"
          :data-source="item.props?.dataSource || 'static'"
          :bound-field="item.props?.boundField"
          :formula="item.props?.formula"
          :form-data="formData"
          :format="item.props?.format || 'code128'"
          :height="item.props?.height || 80"
          :display-value="item.props?.displayValue !== false"
          :show-content="item.props?.showContent || false"
          :line-color="item.props?.lineColor || '#000000'"
          :background-color="item.props?.backgroundColor || '#FFFFFF'"
          :enable-download="item.props?.enableDownload !== false"
          :enable-copy="item.props?.enableCopy !== false"
          :disabled="isDisabled"
          :border="false"
        />
      </view>
    </template>

    <!-- 按钮（H5/App） -->
    <!-- #ifdef H5 || APP-PLUS -->
    <template v-else-if="item.type === 'button'">
      <view class="form-render-item__button" :class="{ 'form-render-item__button--block': item.props?.block }">
        <zq-button
          :type="mapButtonType(item.props?.buttonType)"
          :plain="item.props?.plain"
          :disabled="item.props?.disabled"
          :loading="item.props?.actionType === 'workflow' ? buttonWorkflowLoading : false"
          :block="item.props?.block !== false"
          @click="handleFormButtonClick(item)"
        >
          {{ item.props?.buttonText || item.label }}
        </zq-button>
      </view>
    </template>

    <template v-else-if="item.type === 'button-dropdown'">
      <view class="form-render-item__button" :class="{ 'form-render-item__button--block': item.props?.block }">
        <zq-button
          :type="mapButtonType(item.props?.buttonType)"
          :plain="item.props?.plain"
          :disabled="item.props?.disabled"
          :block="item.props?.block !== false"
          @click="showButtonDropdown = true"
        >
          {{ item.props?.triggerText || item.label }}
        </zq-button>
        <zq-action-sheet
          :show="showButtonDropdown"
          :actions="dropdownActionItems"
          :cancel-text="t('common.cancel')"
          @update:show="showButtonDropdown = $event"
          @select="handleDropdownMenuSelect"
        />
      </view>
    </template>
    <!-- #endif -->

    <!-- 扫码输入 -->
    <template v-else-if="item.type === 'scan-input'">
      <zq-scan-input
        :model-value="modelValue"
        :label="showLabel ? item.label : ''"
        :placeholder="getPlaceholder(item)"
        :disabled="false"
        :input-readonly="isScanInputReadonly"
        :required="isRequired"
        :maxlength="item.props?.maxlength"
        :scan-mode="item.props?.scanMode || 'all'"
        :trim-value="item.props?.trimValue !== false"
        :uppercase="item.props?.uppercase || false"
        :lowercase="item.props?.lowercase || false"
        :validate-pattern="item.props?.validatePattern"
        :dedupe-interval="item.props?.dedupeInterval || 0"
        :show-manual-input="item.props?.showManualInput !== false"
        :border="showBorder"
        :error="hasError"
        :error-message="errorMessage"
        @update:model-value="handleChange"
      />
    </template>

    <!-- 默认：不支持的类型 -->
    <!-- #ifdef MP-WEIXIN || MP-ALIPAY || MP-BAIDU || MP-TOUTIAO || MP-QQ -->
    <template v-else-if="item.type === 'button' || item.type === 'button-dropdown'" />
    <!-- #endif -->
    <template v-else>
      <view class="form-render-item__unsupported">
        <zq-cell :title="item.label" :value="String(modelValue || '')" :border="showBorder" />
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed, ref, watch, onMounted, inject } from 'vue'
import { useI18n } from 'vue-i18n'
import { hasReverseAutoFillEnabled, buildFormDataFilterParams, areFormDataFilterDepsReady, getFormDataFilterDepSignature, areDataSourceFieldDepsReady, getDataSourceFieldDepSignature, mergeOptionsDataModel } from '../../composables/useReverseAutoFill.js'
import { evaluateItemVisibility } from '../../composables/useFormulaCalculation.js'
import { useFieldCustomScript } from '../../composables/useFieldCustomScript.js'
import {
  executeButtonAction,
  useButtonWorkflowLoading,
  wrapMenuItemAsButton,
} from '../../composables/useButtonAction.js'
import { isFieldScriptDisabled } from '../../utils/platform-script.js'
import { request } from '../../utils/request.js'
import {
  getSubTableInitialRowCount,
  getSubTableMinRows,
  subTableRowsNeedAutoRowSync,
  syncSubTableRowsFromColumnOptions,
} from '../../utils/subTableRows.js'
import {
  getSelectColumnOptionsDepSignature,
  loadSelectColumnOptions,
} from '../../utils/loadSelectColumnOptions.js'
import {
  isSubTableCardCollapsible,
  isSubTableCardDefaultCollapsed,
} from '../../utils/subTableCardLayout.js'
import {
  canGoStepsNext,
  resolveStepsMaxAllowedIndex,
  syncStepsProgressField,
} from '../../utils/stepsProgress.js'
import { applyItemDefaultValue } from '../../utils/default-value-resolver.js'

const { t } = useI18n()

const props = defineProps({
  item: {
    type: Object,
    required: true
  },
  modelValue: {
    type: [String, Number, Boolean, Array, Object],
    default: null
  },
  formData: {
    type: Object,
    default: () => ({})
  },
  /** 主表数据（子表行内组件过滤/数据源参数引用主表字段时使用） */
  rootFormData: {
    type: Object,
    default: null
  },
  readonly: {
    type: Boolean,
    default: false
  },
  fieldPermissions: {
    type: Object,
    default: () => ({})
  },
  errors: {
    type: Object,
    default: () => ({})
  },
  isLast: {
    type: Boolean,
    default: false
  },
  forceShowLabel: {
    type: Boolean,
    default: false
  },
  subTableHideLabels: {
    type: Boolean,
    default: false
  },
  nested: {
    type: Boolean,
    default: false
  },
  /** 子表配置（子表行内组件使用） */
  subTableItem: {
    type: Object,
    default: null
  },
  /** 子表按选项自动行：父级传入的驱动列选项 */
  subTableAutoRowOptions: {
    type: Array,
    default: undefined
  },
  /** 是否为编辑已有记录（影响自动行回显策略） */
  isEdit: {
    type: Boolean,
    default: false
  },
  /** 脚本 $disable 控制的禁用状态 */
  scriptDisabled: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:model-value', 'select-item', 'fill-fields'])

const formScriptContext = inject('formScriptContext', computed(() => ({})))
const { buttonWorkflowLoading, isDropdownMenuItemLoading, setWorkflowLoading } =
  useButtonWorkflowLoading()
const showButtonDropdown = ref(false)

const CONTAINER_TYPES = new Set([
  'grid',
  'tabs',
  'collapse',
  'steps',
  'title',
  'alert',
  'sub-table',
  'signature-pad',
  'qrcode-generator',
  'barcode-generator',
  'button',
  'button-dropdown',
])

function mapButtonType(buttonType) {
  const map = {
    primary: 'primary',
    success: 'success',
    warning: 'warning',
    danger: 'danger',
    info: 'info',
    default: 'default',
  }
  return map[buttonType] || 'primary'
}

function buildButtonActionContext(menuItemId) {
  const ctx = formScriptContext.value || {}
  const rootData = props.rootFormData || props.formData
  return {
    model: props.formData,
    rootModel: rootData,
    formCode: ctx.formCode,
    editId: ctx.editId,
    setWorkflowLoading: (loading) => setWorkflowLoading(loading, menuItemId),
  }
}

function handleFormButtonClick(buttonItem) {
  executeButtonAction(buttonItem, buildButtonActionContext())
}

const dropdownActionItems = computed(() => {
  if (props.item.type !== 'button-dropdown') return []
  return (props.item.items || []).map((menuItem) => ({
    name: menuItem.label,
    disabled:
      menuItem.disabled ||
      (menuItem.actionType === 'workflow' &&
        isDropdownMenuItemLoading(menuItem.id)),
    menuItem,
  }))
})

function handleDropdownMenuSelect({ item }) {
  const menuItem = item?.menuItem
  if (!menuItem || item.disabled) return
  executeButtonAction(
    wrapMenuItemAsButton(menuItem),
    buildButtonActionContext(menuItem.id),
  )
}

// 动态选项数据
const dynamicOptions = ref([])
const isLoadingOptions = ref(false)

// 字段自定义脚本（非容器组件）
if (!CONTAINER_TYPES.has(props.item.type) && props.item.field) {
  useFieldCustomScript({
    item: computed(() => props.item),
    formData: computed(() => props.formData),
    rootFormData: computed(() => props.rootFormData || props.formData),
    subTableRows: computed(() => {
      if (!props.subTableItem?.field) return []
      const root = props.rootFormData || props.formData
      return root[props.subTableItem.field] || []
    }),
    effectiveOptions: dynamicOptions,
    onUpdateValue: (value) => {
      emit('update:model-value', value)
    },
  })
}

const isAutoRowsDriverColumn = computed(() => {
  const driverField =
    props.subTableItem?.props?.autoRowsFromField
  return (
    !!driverField &&
    driverField === props.item.field &&
    ['checkbox', 'radio', 'select'].includes(props.item.type)
  )
})

const resolvedAutoRowDriverOptions = computed(() => {
  if (props.subTableAutoRowOptions?.length) {
    return props.subTableAutoRowOptions
  }
  return []
})

function resolveColumnOptionLabel(col, opt, val) {
  if (!opt) {
    return val !== undefined && val !== null && val !== '' ? String(val) : ''
  }
  const ds = col?.dataSource
  const raw = opt._raw ?? opt
  if (ds?.formLabelField && raw[ds.formLabelField] !== undefined) {
    return String(raw[ds.formLabelField])
  }
  if (raw.label !== undefined && raw.label !== '') {
    return String(raw.label)
  }
  return String(opt.label ?? val ?? '')
}

function resolveAutoRowOptionLabel(opt, val) {
  return resolveColumnOptionLabel(props.item, opt, val)
}

const autoRowsDriverDisplayLabel = computed(() => {
  if (!isAutoRowsDriverColumn.value) return ''
  const field = props.item.field
  if (!field) return ''

  const rowData = props.formData || {}
  const val = rowData[field] ?? props.modelValue
  const selected = rowData[`${field}_selectedItem`]
  if (selected) {
    const ds = props.item.dataSource
    if (ds?.formLabelField && selected[ds.formLabelField] !== undefined) {
      return String(selected[ds.formLabelField])
    }
    if (selected.label !== undefined && selected.label !== '') {
      return String(selected.label)
    }
  }

  const opts = resolvedAutoRowDriverOptions.value
  const opt = opts.find((o) => String(o.value) === String(val))
  return resolveAutoRowOptionLabel(opt, val)
})

function getOptionsDataModel() {
  return mergeOptionsDataModel(props.rootFormData || props.formData, props.formData)
}

function clearSelectFieldValue() {
  emit('update:model-value', props.item.props?.multiple ? [] : null)
}

function transformOptions(data, config) {
  const labelField = config.labelField || 'label'
  const valueField = config.valueField || 'value'
  const descField = config.descField || ''
  return (data || []).map((item) => ({
    label: item[labelField],
    value: item[valueField],
    desc: descField ? (item[descField] ?? '') : '',
    _raw: item,
  }))
}

function buildDataSourceParams(config) {
  const params = {}
  const dataModel = getOptionsDataModel()
  if (!config.dataSourceParams?.length) return params

  for (const paramConfig of config.dataSourceParams) {
    let value
    switch (paramConfig.valueSource) {
      case 'fixed':
        if (paramConfig.fixedValue !== undefined && paramConfig.fixedValue !== '') {
          value = paramConfig.fixedValue
        } else if (paramConfig.default !== undefined) {
          value = paramConfig.default
        }
        break
      case 'field':
        if (paramConfig.sourceField) {
          value = dataModel[paramConfig.sourceField]
        }
        break
      default:
        break
    }
    if (value !== undefined && value !== '') {
      params[paramConfig.name] = value
    } else if (paramConfig.required && paramConfig.default !== undefined) {
      params[paramConfig.name] = paramConfig.default
    }
  }
  return params
}

async function loadDataSourceOptions(config) {
  if (!config.dataSourceCode) return

  const dataModel = getOptionsDataModel()
  if (
    config.dataSourceParams?.some((p) => p.valueSource === 'field' && p.sourceField) &&
    !areDataSourceFieldDepsReady(config, dataModel)
  ) {
    dynamicOptions.value = []
    return
  }

  try {
    isLoadingOptions.value = true
    const params = buildDataSourceParams(config)
    const response = await request({
      url: `/api/core/data-source/execute/${config.dataSourceCode}`,
      method: 'GET',
      data: params,
    })
    const data = Array.isArray(response)
      ? response
      : response?.list || response?.data || response?.items || []
    dynamicOptions.value = transformOptions(data, config)
  } catch (error) {
    console.error('加载数据源失败:', error)
    dynamicOptions.value = []
  } finally {
    isLoadingOptions.value = false
  }
}

// 容器状态
const activeTab = ref(0)
const activeStep = ref(0)

const stepsItemCount = computed(() =>
  props.item.type === 'steps' ? (props.item.items || []).length : 0,
)

watch(
  () =>
    props.item.type === 'steps' && props.item.props?.progressField
      ? props.formData[props.item.props.progressField]
      : undefined,
  () => {
    if (props.item.type !== 'steps' || !props.item.props?.progressField) return
    activeStep.value = resolveStepsMaxAllowedIndex(
      props.item.props,
      props.formData,
      stepsItemCount.value,
    )
  },
  { immediate: true },
)

function handleStepsPrev() {
  if (activeStep.value > 0) activeStep.value -= 1
}

function handleStepsNext() {
  const next = activeStep.value + 1
  if (!canGoStepsNext(activeStep.value, props.item.props, props.formData, stepsItemCount.value)) {
    return
  }
  activeStep.value = next
  syncStepsProgressField(next, props.item.props, props.formData)
}

const showStepsNextButton = computed(
  () =>
    props.item.type === 'steps' &&
    canGoStepsNext(activeStep.value, props.item.props, props.formData, stepsItemCount.value),
)
// activeCollapse: Set 存储展开的面板索引
const activeCollapse = ref(new Set([0]))

// 计算属性
const itemClass = computed(() => {
  return [
    `form-render-item--${props.item.type}`,
    { 'form-render-item--required': isRequired.value },
    { 'form-render-item--error': hasError.value }
  ]
})

const showLabel = computed(() => {
  if (props.subTableHideLabels) return false
  if (props.forceShowLabel) return !!props.item.label
  return !props.item.hideLabel && props.item.label
})

const isRequired = computed(() => {
  // 支持两种方式：props.required 或 rules 中的 required
  if (props.item.props?.required) return true
  const rules = props.item.rules || []
  return rules.some(r => r.required)
})

const isDisabled = computed(() => {
  if (props.scriptDisabled) return true
  if (props.item.field && isFieldScriptDisabled(props.rootFormData || props.formData, props.item.field)) {
    return true
  }
  return props.item.props?.disabled
})

function getFieldPermissionType(fieldName) {
  if (!fieldName) return 'write'
  const perm = props.fieldPermissions[fieldName]
  if (!perm) return 'write'
  return perm.permission_type || perm.permission || 'write'
}

const isReadonly = computed(() => {
  if (props.readonly) return true
  if (props.item.props?.readonly) return true
  const permType = getFieldPermissionType(props.item.field)
  return permType === 'read' || permType === 'masked'
})

// 扫码输入：手动输入只读（关闭手动输入时）；扫码暂不限制只读
const isScanInputReadonly = computed(() => {
  return props.item.props?.showManualInput === false
})

// 检查子组件是否可见（用于嵌套组件的显示条件）
function isChildVisible(child) {
  if (child.mobileOptions?.hidden) return false
  const perm = props.fieldPermissions[child.field]
  if (perm?.permission_type === 'hidden') return false
  const rootData = props.rootFormData || props.formData
  return evaluateItemVisibility(child, props.formData, rootData)
}

// 将栅格数据按行重新组织（原数据是按列存储的）
// 原结构：columns: [{ children: [A, D] }, { children: [B, E] }, { children: [C, F] }]
// 转换后：[[A, B, C], [D, E, F]] 按行排列
const gridChildrenByRow = computed(() => {
  if (props.item.type !== 'grid' || !props.item.columns) return []
  
  const columns = props.item.columns
  // 找出最大行数
  const maxRows = Math.max(...columns.map(col => (col.children || []).length))
  
  const rows = []
  for (let rowIndex = 0; rowIndex < maxRows; rowIndex++) {
    for (let colIndex = 0; colIndex < columns.length; colIndex++) {
      const child = columns[colIndex].children?.[rowIndex]
      if (child) {
        rows.push({
          child,
          isLast: rowIndex === maxRows - 1 && colIndex === columns.length - 1
        })
      }
    }
  }
  return rows
})

// 检查子表单中的子组件是否可见（使用行数据作为 model）
function isSubTableChildVisible(child, rowData) {
  if (child.mobileOptions?.hidden) return false
  const perm = props.fieldPermissions[child.field]
  if (perm?.permission_type === 'hidden') return false
  const rootData = props.rootFormData || props.formData
  return evaluateItemVisibility(child, rowData, rootData)
}

// 布局/装饰组件类型（移动端不渲染）
const LAYOUT_COMPONENT_TYPES = ['divider', 'spacer', 'text', 'html', 'tip']
const isLayoutComponent = computed(() => {
  return LAYOUT_COMPONENT_TYPES.includes(props.item.type)
})

// 获取 alert 图标
function getAlertIcon(type) {
  const iconMap = {
    success: 'check-circle',
    warning: 'alert-triangle',
    error: 'x-circle',
    info: 'info',
    primary: 'info'
  }
  return iconMap[type] || 'info'
}

// 获取 alert 颜色
function getAlertColor(type) {
  const colorMap = {
    success: '#10b981',
    warning: '#f59e0b',
    error: '#ef4444',
    info: '#6b7280',
    primary: 'var(--color-primary)'
  }
  return colorMap[type] || '#6b7280'
}

const hasError = computed(() => {
  return !!props.errors[props.item.field]
})

// 是否显示底部边框（最后一项不显示）
const showBorder = computed(() => {
  return !props.isLast
})

const errorMessage = computed(() => {
  return props.errors[props.item.field] || ''
})

// collapse 展开判断
function isCollapseExpanded(panelIndex) {
  return activeCollapse.value.has(panelIndex)
}

// collapse 切换（支持手风琴模式）
function handleCollapseToggle(panelIndex, expanded) {
  const accordion = props.item.props?.accordion
  if (accordion) {
    // 手风琴：只保留当前展开项
    activeCollapse.value = new Set(expanded ? [panelIndex] : [])
  } else {
    const next = new Set(activeCollapse.value)
    if (expanded) {
      next.add(panelIndex)
    } else {
      next.delete(panelIndex)
    }
    activeCollapse.value = next
  }
}

// tabs 数据
const tabItems = computed(() => {
  return (props.item.items || []).map((tab, index) => ({
    name: index,
    title: tab.title || tab.label || `Tab ${index + 1}`
  }))
})

// steps 数据
const stepItems = computed(() => {
  return (props.item.items || []).map((step) => ({
    title: step.title || step.label || '',
    desc: step.description || ''
  }))
})

// 子表数据
const subTableData = computed(() => {
  const val = props.modelValue
  return Array.isArray(val) ? val : []
})

/** 子表：按指定 select 列的选项自动生成行 */
const autoRowsFromField = computed(() =>
  props.item.type === 'sub-table'
    ? props.item.props?.autoRowsFromField
    : undefined,
)

const autoRowsDriverColumn = computed(() => {
  const field = autoRowsFromField.value
  if (!field) return null
  return (
    props.item.children?.find(
      (c) =>
        c.field === field &&
        ['checkbox', 'radio', 'select'].includes(c.type),
    ) ?? null
  )
})

const isSubTableAutoRows = computed(
  () => props.item.type === 'sub-table' && !!autoRowsFromField.value,
)

const autoRowsLastDepSig = ref('')
const autoRowsSyncing = ref(false)
const subTableAutoRowOptionsCache = ref([])

function getSubTableOptionsDataModel() {
  return mergeOptionsDataModel(props.rootFormData || props.formData, {})
}

function getColumnDefaultValue(col) {
  const colDefaults = {}
  if (applyItemDefaultValue(colDefaults, col)) {
    return colDefaults[col.field]
  }
  if (col.type === 'checkbox') return []
  if (col.type === 'switch') return false
  if (col.type === 'number' || col.type === 'input-number') return 0
  if (col.props?.multiple) return []
  return null
}

async function refreshSubTableAutoRows(force = false) {
  if (props.item.type !== 'sub-table' || !autoRowsDriverColumn.value) return
  if (props.readonly) {
    const col = autoRowsDriverColumn.value
    const dataModel = getSubTableOptionsDataModel()
    try {
      subTableAutoRowOptionsCache.value = await loadSelectColumnOptions(
        col,
        dataModel,
      )
    } catch (error) {
      console.error('子表按选项自动行加载选项失败:', error)
    }
    return
  }

  const col = autoRowsDriverColumn.value
  const dataModel = getSubTableOptionsDataModel()
  const depSig = getSelectColumnOptionsDepSignature(col, dataModel)

  if (!force && depSig === autoRowsLastDepSig.value) {
    const rows = subTableData.value
    if (!subTableRowsNeedAutoRowSync(rows, col.field)) {
      return
    }
  }

  const currentRows = subTableData.value

  if (
    !force &&
    props.isEdit &&
    autoRowsLastDepSig.value === '' &&
    currentRows.length > 0
  ) {
    try {
      autoRowsSyncing.value = true
      const options = await loadSelectColumnOptions(col, dataModel)
      subTableAutoRowOptionsCache.value = options
      if (subTableRowsNeedAutoRowSync(currentRows, col.field)) {
        emit(
          'update:model-value',
          syncSubTableRowsFromColumnOptions({
            subTableItem: props.item,
            columnField: col.field,
            options,
            rows: currentRows,
            getColumnDefaultValue,
          }),
        )
      }
      autoRowsLastDepSig.value = depSig
    } catch (error) {
      console.error('子表按选项自动行同步失败:', error)
    } finally {
      autoRowsSyncing.value = false
    }
    return
  }

  autoRowsSyncing.value = true
  try {
    const options = await loadSelectColumnOptions(col, dataModel)
    subTableAutoRowOptionsCache.value = options
    emit(
      'update:model-value',
      syncSubTableRowsFromColumnOptions({
        subTableItem: props.item,
        columnField: col.field,
        options,
        rows: currentRows,
        getColumnDefaultValue,
      }),
    )
    autoRowsLastDepSig.value = depSig
  } catch (error) {
    console.error('子表按选项自动行同步失败:', error)
  } finally {
    autoRowsSyncing.value = false
  }
}

watch(
  () => {
    if (props.item.type !== 'sub-table' || !autoRowsDriverColumn.value) {
      return undefined
    }
    return getSelectColumnOptionsDepSignature(
      autoRowsDriverColumn.value,
      getSubTableOptionsDataModel(),
    )
  },
  () => {
    void refreshSubTableAutoRows()
  },
  { immediate: true },
)

watch(autoRowsFromField, () => {
  autoRowsLastDepSig.value = ''
  void refreshSubTableAutoRows(true)
})

function getSubTableRowDriverLabel(row) {
  if (!isSubTableAutoRows.value || !autoRowsFromField.value || !row) return '-'
  const field = autoRowsFromField.value
  const col = autoRowsDriverColumn.value
  if (!col) return '-'

  const val = row[field]
  const selected = row[`${field}_selectedItem`]
  if (selected) {
    const ds = col.dataSource
    if (ds?.formLabelField && selected[ds.formLabelField] !== undefined) {
      return String(selected[ds.formLabelField])
    }
    if (selected.label !== undefined && selected.label !== '') {
      return String(selected.label)
    }
  }

  const opts = subTableAutoRowOptionsCache.value
  const opt = opts.find((o) => String(o.value) === String(val))
  const label = resolveColumnOptionLabel(col, opt, val)
  return label || '-'
}

const subTableCardCollapsible = computed(() =>
  props.item.type === 'sub-table' && isSubTableCardCollapsible(props.item.props || {}),
)

const subTableListGridStyle = computed(() => ({
  display: 'grid',
  gridTemplateColumns: '1fr',
  gap: '16rpx',
}))

const subTableCollapsedIds = ref(new Set())
const subTableCollapseInitialized = ref(new Set())

function isSubTableRowCollapsed(row) {
  if (!subTableCardCollapsible.value) return false
  return subTableCollapsedIds.value.has(row._id)
}

function toggleSubTableRowCollapse(row) {
  if (!subTableCardCollapsible.value || !row?._id) return
  const next = new Set(subTableCollapsedIds.value)
  if (next.has(row._id)) {
    next.delete(row._id)
  } else {
    next.add(row._id)
  }
  subTableCollapsedIds.value = next
}

function syncSubTableCollapsedRows(rows) {
  if (props.item.type !== 'sub-table') return
  if (!subTableCardCollapsible.value) {
    subTableCollapsedIds.value = new Set()
    subTableCollapseInitialized.value = new Set()
    return
  }

  const currentIds = new Set(rows.map((row) => row._id).filter(Boolean))
  const nextCollapsed = new Set(
    [...subTableCollapsedIds.value].filter((id) => currentIds.has(id)),
  )
  const nextInitialized = new Set(
    [...subTableCollapseInitialized.value].filter((id) => currentIds.has(id)),
  )
  const defaultCollapsed = isSubTableCardDefaultCollapsed(props.item.props || {})

  rows.forEach((row) => {
    if (!row._id || nextInitialized.has(row._id)) return
    nextInitialized.add(row._id)
    if (defaultCollapsed) {
      nextCollapsed.add(row._id)
    }
  })

  subTableCollapsedIds.value = nextCollapsed
  subTableCollapseInitialized.value = nextInitialized
}

watch(
  () => [
    subTableData.value,
    subTableCardCollapsible.value,
    props.item.props?.cardDefaultCollapsed,
  ],
  ([rows]) => {
    syncSubTableCollapsedRows(rows || [])
  },
  { deep: true, immediate: true },
)

// 子表初始化：按「必填 / 最小行数」补齐默认行（按选项自动行时跳过）
watch(
  () => [props.item.type, props.item.props?.required, props.item.props?.minRows, props.item.props?.autoRowsFromField],
  () => {
    if (props.item.type !== 'sub-table' || props.readonly) {
      return
    }
    if (props.item.props?.autoRowsFromField) {
      return
    }
    const target = getSubTableInitialRowCount(props.item.props || {})
    if (target <= 0) {
      return
    }
    const val = props.modelValue
    const rows = Array.isArray(val) ? [...val] : []
    if (rows.length >= target) {
      return
    }
    while (rows.length < target) {
      const newRow = { _id: `${Date.now()}_${Math.random()}` }
      const children = props.item.children || []
      children.forEach((child) => {
        newRow[child.field] = getColumnDefaultValue(child)
      })
      rows.push(newRow)
    }
    emit('update:model-value', rows)
  },
  { immediate: true },
)

// 方法
function getPlaceholder(item) {
  return item.mobileOptions?.placeholder || item.props?.placeholder || t('form.pleaseInput')
}

// 根据 dateLinkedField + dateLinkedRule 计算日期 min/max 限制
// rule: lt(早于) | lte(早于等于) | gt(晚于) | gte(晚于等于)
function getDateLimit(item, type) {
  const linkedField = item.props?.dateLinkedField
  const rule = item.props?.dateLinkedRule
  if (!linkedField || !rule) return ''
  const linkedValue = props.formData?.[linkedField]
  if (!linkedValue) return ''
  // lt/lte → 当前字段必须早于关联字段 → max = linkedValue
  // gt/gte → 当前字段必须晚于关联字段 → min = linkedValue
  if (type === 'max' && (rule === 'lt' || rule === 'lte')) return linkedValue
  if (type === 'min' && (rule === 'gt' || rule === 'gte')) return linkedValue
  return ''
}

function getFormSelectorFilterParams(item) {
  const filters = item.formSelectorConfig?.formFilters || []
  if (!filters.length) return {}
  return buildFormDataFilterParams(filters, props.formData)
}

// 获取选项数据（支持静态和动态数据源）
function getOptions(item) {
  if (isAutoRowsDriverColumn.value && resolvedAutoRowDriverOptions.value.length) {
    return resolvedAutoRowDriverOptions.value
  }
  // 如果有动态加载的选项，优先使用
  if (dynamicOptions.value.length > 0) {
    return dynamicOptions.value
  }
  // 否则使用静态选项
  return item.options || []
}

// 加载表单数据选项
async function loadFormDataOptions(config) {
  if (!config.formCode || !config.formLabelField || !config.formValueField) return

  const dataModel = getOptionsDataModel()
  if (
    config.formFilters?.length &&
    !areFormDataFilterDepsReady(config.formFilters, dataModel)
  ) {
    dynamicOptions.value = []
    return
  }

  try {
    isLoadingOptions.value = true

    const params = {
      page: 1,
      pageSize: config.formPageSize || 1000,
      ...buildFormDataFilterParams(config.formFilters || [], dataModel),
    }

    const response = await request({
      url: `/api/online_dev/form-data/${config.formCode}/list`,
      method: 'GET',
      data: params,
    })

    const items = response?.items || []

    dynamicOptions.value = items.map((item) => ({
      label: item[config.formLabelField] ?? '',
      value: item[config.formValueField] ?? '',
      desc: config.formDescField ? (item[config.formDescField] ?? '') : '',
      _raw: item,
    })).filter((opt) => opt.value !== '' && opt.value !== null && opt.value !== undefined)

  } catch (error) {
    console.error('加载表单数据失败:', error)
    dynamicOptions.value = []
  } finally {
    isLoadingOptions.value = false
  }
}

// 加载选项数据的通用函数
function loadOptionsData() {
  const dataSource = props.item.dataSource
  if (!dataSource) return

  if (dataSource.type === 'formData' && dataSource.formCode) {
    loadFormDataOptions(dataSource)
  } else if (dataSource.type === 'dataSource' && dataSource.dataSourceCode) {
    loadDataSourceOptions(dataSource)
  }
}

// 初始化加载选项数据
onMounted(() => {
  if (!isAutoRowsDriverColumn.value) {
    loadOptionsData()
  }
})

// 监听数据源配置变化
watch(
  () => {
    const ds = props.item.dataSource
    return ds
      ? `${ds.type}-${ds.formCode || ''}-${ds.formLabelField || ''}-${ds.formValueField || ''}-${ds.formDescField || ''}`
      : ''
  },
  (newVal, oldVal) => {
    if (newVal && newVal !== oldVal) {
      loadOptionsData()
    }
  },
  { immediate: false }
)

// 监听表单数据过滤条件中的源字段变化
watch(
  () => {
    const dataSource = props.item.dataSource
    if (dataSource?.type === 'formData' && dataSource.formFilters?.length) {
      return getFormDataFilterDepSignature(
        dataSource.formFilters,
        getOptionsDataModel(),
      )
    }
    return undefined
  },
  (newVal, oldVal) => {
    const dataSource = props.item.dataSource
    if (dataSource?.type !== 'formData' || !dataSource.formCode || !newVal) {
      return
    }

    const dataModel = getOptionsDataModel()
    if (!areFormDataFilterDepsReady(dataSource.formFilters, dataModel)) {
      dynamicOptions.value = []
      if (oldVal !== undefined && newVal !== oldVal && !hasReverseAutoFillEnabled(props.item)) {
        clearSelectFieldValue()
      }
      return
    }

    if (oldVal !== undefined && newVal !== oldVal && !hasReverseAutoFillEnabled(props.item)) {
      clearSelectFieldValue()
    }
    loadFormDataOptions(dataSource)
  },
  { immediate: true },
)

// 监听数据源 field 类型参数对应的表单字段变化
watch(
  () => {
    const dataSource = props.item.dataSource
    if (dataSource?.type === 'dataSource' && dataSource.dataSourceParams?.length) {
      const fieldParams = dataSource.dataSourceParams.filter(
        (p) => p.valueSource === 'field' && p.sourceField,
      )
      if (fieldParams.length > 0) {
        return getDataSourceFieldDepSignature(dataSource, getOptionsDataModel())
      }
    }
    return undefined
  },
  (newVal, oldVal) => {
    const dataSource = props.item.dataSource
    if (
      dataSource?.type !== 'dataSource' ||
      !dataSource.dataSourceCode ||
      newVal === undefined
    ) {
      return
    }

    const dataModel = getOptionsDataModel()
    if (!areDataSourceFieldDepsReady(dataSource, dataModel)) {
      dynamicOptions.value = []
      if (oldVal !== undefined && newVal !== oldVal) {
        clearSelectFieldValue()
      }
      return
    }

    if (oldVal !== undefined && newVal !== oldVal) {
      clearSelectFieldValue()
    }
    loadDataSourceOptions(dataSource)
  },
  { immediate: true },
)

function handleChange(value) {
  emit('update:model-value', value)
}

function handleSelectItem(item) {
  // 表单选择器选中项，存储完整数据供关联字段使用
  if (props.item.field) {
    const field = props.item.field
    emit('select-item', {
      field,
      selectedItem: Array.isArray(item) ? (item[0] || undefined) : item,
      selectedItems: Array.isArray(item) ? item : (item ? [item] : [])
    })
  }
}

function handleOcrFillFields(data) {
  // 直接 emit fill-fields，由 form-render.vue 统一批量更新 formData
  // 避免通过 update:model-value 逐条传递时被嵌套容器二次包装导致格式错乱
  if (data && typeof data === 'object') {
    emit('fill-fields', data)
  }
}

function handleCollapseChange(index, expanded) {
  if (expanded) {
    if (!activeCollapse.value.includes(index)) {
      activeCollapse.value.push(index)
    }
  } else {
    activeCollapse.value = activeCollapse.value.filter(i => i !== index)
  }
}

function isChecked(value) {
  const arr = Array.isArray(props.modelValue) ? props.modelValue : []
  return arr.includes(value)
}

function handleCheckboxChange(value, checked) {
  let arr = Array.isArray(props.modelValue) ? [...props.modelValue] : []
  if (checked) {
    if (!arr.includes(value)) {
      arr.push(value)
    }
  } else {
    arr = arr.filter(v => v !== value)
  }
  emit('update:model-value', arr)
}


// 子表操作
function addSubTableRow() {
  const newRow = { _id: `${Date.now()}_${Math.random()}` }
  const children = props.item.children || []
  children.forEach(child => {
    newRow[child.field] = getColumnDefaultValue(child)
  })
  const arr = [...subTableData.value, newRow]
  emit('update:model-value', arr)
}

function removeSubTableRow(index) {
  const arr = [...subTableData.value]
  arr.splice(index, 1)
  emit('update:model-value', arr)
}

function confirmRemoveSubTableRow(index) {
  uni.showModal({
    title: t('common.confirm'),
    content: t('form.confirmDeleteRow'),
    confirmColor: '#ef4444',
    success: (res) => {
      if (res.confirm) {
        removeSubTableRow(index)
      }
    }
  })
}

// 用于标记当前行是否正在被 handleSubTableSelectItem 处理（避免重复 emit）
const _pendingSelectItemRows = new Set()

function updateSubTableField(rowIndex, field, value) {
  // 如果当前行正在被 handleSubTableSelectItem 处理，跳过（由后者统一 emit）
  if (_pendingSelectItemRows.has(rowIndex)) return
  const arr = [...subTableData.value]
  if (arr[rowIndex]) {
    arr[rowIndex] = { ...arr[rowIndex], [field]: value }
    emit('update:model-value', arr)
  }
}


// 获取子表单某行的错误信息（转换为子组件可用的格式）
function getSubTableErrors(rowIndex) {
  const result = {}
  const prefix = `${props.item.field}[${rowIndex}].`
  Object.keys(props.errors).forEach(key => {
    if (key.startsWith(prefix)) {
      const childField = key.substring(prefix.length)
      result[childField] = props.errors[key]
    }
  })
  return result
}

// 处理子表单中的选中项变化（用于子表单内的值关联）
// currentField: 触发 select-item 的字段名（即 form-selector 的 field，其 update:model-value 与本事件同步触发）
function handleSubTableSelectItem(rowIndex, currentField, data) {
  const { field, selectedItem, selectedItems } = data

  // 标记该行正在处理，阻止 updateSubTableField 重复 emit
  _pendingSelectItemRows.add(rowIndex)

  const arr = [...subTableData.value]
  if (!arr[rowIndex]) {
    _pendingSelectItemRows.delete(rowIndex)
    return
  }

  let row = { ...arr[rowIndex] }

  // 手动写入 currentField 的最新值（update:model-value 与本事件同步，subTableData 还未更新）
  const childConfig = props.item.children?.find(c => c.field === currentField)
  const valueField = childConfig?.formSelectorConfig?.valueField || 'id'
  if (Array.isArray(selectedItems) && selectedItems.length > 0) {
    const isMultiple = childConfig?.props?.multiple || false
    row[currentField] = isMultiple
      ? selectedItems.map(i => i[valueField] ?? i.id)
      : (selectedItem?.[valueField] ?? selectedItem?.id ?? null)
  } else {
    // 清空选择
    row[currentField] = childConfig?.props?.multiple ? [] : null
  }

  // 存储选中项完整数据
  row[`${field}_selectedItem`] = selectedItem
  row[`${field}_selectedItems`] = selectedItems

  // 执行子表单内的值关联
  const children = props.item.children || []
  for (const child of children) {
    if (child.props?.enableValueLink &&
        child.props?.valueSourceField === field &&
        child.props?.valueDisplayField) {
      const displayField = child.props.valueDisplayField
      let linkedValue = ''
      if (selectedItem && typeof selectedItem === 'object') {
        linkedValue = selectedItem[displayField] ?? ''
      }
      if (linkedValue !== '' && linkedValue !== undefined && linkedValue !== null) {
        row[child.field] = linkedValue
      }
    }
  }

  arr[rowIndex] = row
  emit('update:model-value', arr)

  // 清除标志位
  _pendingSelectItemRows.delete(rowIndex)

  // 向上透传 select-item（供主表值关联使用）
  emit('select-item', data)
}
</script>

<style lang="scss" scoped>
.form-render-item {
  width: 100%;
}

.form-render-item__grid {
  display: flex;
  flex-direction: column;
  gap: 0;
}

.form-render-item__grid-col {
  width: 100%;
}

.form-render-item__tab-content {
  padding: 16rpx 0;
}

.form-render-item__text {
  padding: 24rpx 32rpx;
  font-size: 28rpx;
  color: var(--color-text-secondary);
}

.form-render-item__title {
  padding: 32rpx 32rpx 16rpx;
}

.form-render-item__title-text {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

.form-render-item__label {
  display: flex;
  align-items: center;
  padding: 16rpx 32rpx 8rpx;
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.form-render-item__required {
  color: var(--color-error);
  margin-right: 4rpx;
}

.form-render-item__error {
  padding: 8rpx 32rpx;
  font-size: 24rpx;
  color: var(--color-error);
}

.form-render-item__number {
  background-color: var(--color-bg-card);
}

.form-render-item__number-body {
  padding: 12rpx 32rpx 16rpx;
}

.form-render-item__radio,
.form-render-item__checkbox {
  background-color: var(--color-bg-card);
  padding-bottom: 16rpx;
}

.form-render-item__textarea {
  padding: 0 32rpx;
}

.form-render-item__radio-group,
.form-render-item__checkbox-group {
  display: flex;
  flex-wrap: wrap;
  gap: 24rpx;
  padding: 0 32rpx;
}

.form-render-item__slider {
  background-color: var(--color-bg-card);
  padding-bottom: 24rpx;
}

.form-render-item__slider-body {
  padding: 0 32rpx;
}

.form-render-item__auto-row-value {
  color: var(--color-text-primary);
  font-size: 28rpx;
}

.form-render-item__subtable {
  margin: 16rpx 0;
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  overflow: hidden;
  box-shadow: 0 2rpx 12rpx rgba(0, 0, 0, 0.06);
}

.form-render-item__subtable-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.form-render-item__subtable-title {
  font-size: 30rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.form-render-item__subtable-empty {
  padding: 32rpx;
  background-color: var(--color-bg-card);
}

.form-render-item__subtable-list {
  padding: 16rpx 24rpx 0;
}

.form-render-item__subtable-card {
  margin: 0;
}

.form-render-item__subtable-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.form-render-item__subtable-card-title {
  display: flex;
  align-items: center;
  gap: 12rpx;
  flex: 1;
  min-width: 0;
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.form-render-item__subtable-card-driver {
  flex: 1;
  min-width: 0;
  font-size: 28rpx;
  font-weight: 500;
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.form-render-item__subtable-card-chevron {
  transition: transform 0.2s ease;
}

.form-render-item__subtable-card-chevron--collapsed {
  transform: rotate(-90deg);
}

.form-render-item__subtable-card-delete {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8rpx;
}

.form-render-item__subtable-add {
  grid-column: 1 / -1;
  margin: 16rpx 24rpx;
}

.form-render-item__subtable-card-body {
  padding-top: 8rpx;
}

.form-render-item__signature {
  margin-top: 24rpx;
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  padding: 30rpx;
  box-shadow: 0 2rpx 12rpx rgba(0, 0, 0, 0.04);
}

.form-render-item__qrcode {
  margin-top: 24rpx;
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  padding: 30rpx;
  box-shadow: 0 2rpx 12rpx rgba(0, 0, 0, 0.04);
}

.form-render-item__steps {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  overflow: hidden;
  margin-bottom: 0;
  margin-top: 24rpx;
  padding-top: 32rpx;
}

.form-render-item__steps-content {
  background-color: var(--color-bg-page);
}

.form-render-item__steps--nested {
  border-radius: 0;
  margin-top: 0;
  padding-top: 0;
}

.form-render-item__collapse {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  overflow: hidden;
  margin-top: 24rpx;
}

.form-render-item__collapse--nested {
  border-radius: 0;
  margin-top: 0;
}

.form-render-item__collapse-pane {
  margin: -24rpx -32rpx;
}

.form-render-item__step-pane {
  background-color: var(--color-bg-page);
}

.form-render-item__steps-footer {
  display: flex;
  align-items: center;
  padding: 24rpx 32rpx;
  background-color: var(--color-bg-card);
  border-top: 1rpx solid var(--color-divider);
}

.form-render-item__steps-footer-spacer {
  flex: 1;
}

.form-render-item__tabs {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  overflow: hidden;
  margin-bottom: 0;
  margin-top: 24rpx;
  padding-top: 16rpx;
}

.form-render-item__tabs-content {
  background-color: var(--color-bg-page);
}

.form-render-item__tabs--nested {
  border-radius: 0;
  margin-top: 0;
  padding-top: 0;
}

.form-render-item__tab-pane {
  background-color: var(--color-bg-page);
}

.form-render-item__unsupported {
  opacity: 0.6;
}

.form-render-item__selector-card {
  background-color: var(--color-bg-card);
  padding: 24rpx 32rpx;
  border-radius: 0;
  position: relative;
  
  &.has-border::after {
    content: '';
    position: absolute;
    bottom: 0;
    left: 32rpx;
    right: 32rpx;
    height: 1rpx;
    background-color: var(--color-divider);
  }
}

.form-render-item__selector-label {
  display: flex;
  align-items: center;
  font-size: 28rpx;
  color: var(--color-text-primary);
  margin-bottom: 16rpx;
}

// 标题组件样式
.form-render-item__form-title {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 20rpx;
  margin: 24rpx 0;
  border-radius: 40rpx;
  background-color: var(--color-primary-bg);
}

.form-render-item__form-title--primary {
  background-color: var(--color-primary-bg);
  
  .form-render-item__form-title-bar {
    background-color: var(--color-primary);
  }
  
  .form-render-item__form-title-text {
    color: var(--color-primary);
  }
}

.form-render-item__form-title--success {
  background-color: rgba(16, 185, 129, 0.1);
  
  .form-render-item__form-title-bar {
    background-color: var(--color-success);
  }
  
  .form-render-item__form-title-text {
    color: var(--color-success);
  }
}

.form-render-item__form-title--warning {
  background-color: rgba(245, 158, 11, 0.1);
  
  .form-render-item__form-title-bar {
    background-color: var(--color-warning);
  }
  
  .form-render-item__form-title-text {
    color: var(--color-warning);
  }
}

.form-render-item__form-title--danger {
  background-color: rgba(239, 68, 68, 0.1);
  
  .form-render-item__form-title-bar {
    background-color: var(--color-error);
  }
  
  .form-render-item__form-title-text {
    color: var(--color-error);
  }
}

.form-render-item__form-title--info {
  background-color: rgba(107, 114, 128, 0.1);
  
  .form-render-item__form-title-bar {
    background-color: var(--color-info);
  }
  
  .form-render-item__form-title-text {
    color: var(--color-info);
  }
}

.form-render-item__form-title-bar {
  width: 6rpx;
  height: 32rpx;
  border-radius: 4rpx;
  flex-shrink: 0;
}

.form-render-item__form-title-text {
  font-size: 30rpx;
  font-weight: 600;
}

// 警告提示组件样式
.form-render-item__alert {
  display: flex;
  align-items: flex-start;
  gap: 16rpx;
  padding: 24rpx;
  margin: 24rpx 0;
  border-radius: 40rpx;
}

.form-render-item__alert--info {
  background-color: rgba(107, 114, 128, 0.1);
  
  .form-render-item__alert-icon {
    color: var(--color-info);
  }
  
  .form-render-item__alert-title {
    color: var(--color-info);
  }
}

.form-render-item__alert--success {
  background-color: rgba(16, 185, 129, 0.1);
  
  .form-render-item__alert-icon {
    color: var(--color-success);
  }
  
  .form-render-item__alert-title {
    color: var(--color-success);
  }
}

.form-render-item__alert--warning {
  background-color: rgba(245, 158, 11, 0.1);
  
  .form-render-item__alert-icon {
    color: var(--color-warning);
  }
  
  .form-render-item__alert-title {
    color: var(--color-warning);
  }
}

.form-render-item__alert--error {
  background-color: rgba(239, 68, 68, 0.1);
  
  .form-render-item__alert-icon {
    color: var(--color-error);
  }
  
  .form-render-item__alert-title {
    color: var(--color-error);
  }
}

.form-render-item__alert--primary {
  background-color: var(--color-primary-bg);
  
  .form-render-item__alert-icon {
    color: var(--color-primary);
  }
  
  .form-render-item__alert-title {
    color: var(--color-primary);
  }
}

.form-render-item__alert-icon {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  height: 40rpx;
}

.form-render-item__alert-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.form-render-item__alert-title {
  font-size: 28rpx;
  font-weight: 500;
}

.form-render-item__alert-desc {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  line-height: 1.5;
}

.form-render-item__ai-ocr {
  margin: 16rpx 0;
  padding: 0 32rpx;
}

.form-render-item__button {
  padding: 16rpx 32rpx;
}

.form-render-item__button--block {
  width: 100%;
}
</style>

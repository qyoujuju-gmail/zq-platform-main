#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""数据源 chart-table 结果转换测试"""
from core.data_source.service import DataSourceService


class TestChartTableTransform:
    def test_transform_to_chart_table_with_config(self):
        data = [
            {'name': '张三', 'dept': '销售部', 'amount': 12000},
            {'name': '李四', 'dept': '技术部', 'amount': 15000},
        ]
        config = {
            'column_fields': ['name', 'amount', 'dept'],
            'column_labels': ['姓名', '金额', '部门'],
            'include_header': True,
        }

        result = DataSourceService._transform_to_chart_table(data, config)

        assert result == {
            'header': ['姓名', '金额', '部门'],
            'dataset': [
                ['张三', '12000', '销售部'],
                ['李四', '15000', '技术部'],
            ],
        }

    def test_transform_to_chart_table_auto_fields(self):
        data = [
            {'region': '华东', 'sales': 100},
            {'region': '华南', 'sales': 80},
        ]

        result = DataSourceService._transform_to_chart_table(data, {})

        assert result['header'] == ['region', 'sales']
        assert result['dataset'] == [['华东', '100'], ['华南', '80']]

    def test_transform_to_chart_table_without_header(self):
        data = [{'name': '王五'}]

        result = DataSourceService._transform_to_chart_table(
            data,
            {'column_fields': ['name'], 'include_header': False},
        )

        assert 'header' not in result
        assert result['dataset'] == [['王五']]

    def test_transform_to_chart_table_empty(self):
        result = DataSourceService._transform_to_chart_table([], {})

        assert result == {'header': [], 'dataset': []}

    def test_transform_to_chart_table_empty_header_labels_use_field_names(self):
        data = [
            {'name': '张三', 'dept': '销售部'},
        ]
        config = {
            'column_fields': ['name', 'dept'],
            'column_labels': ['', ''],
            'include_header': True,
        }

        result = DataSourceService._transform_to_chart_table(data, config)

        assert result['header'] == ['name', 'dept']

    def test_transform_to_chart_table_partial_header_labels(self):
        data = [{'name': '张三', 'amount': 100}]
        config = {
            'column_fields': ['name', 'amount'],
            'column_labels': ['姓名', ''],
        }

        result = DataSourceService._transform_to_chart_table(data, config)

        assert result['header'] == ['姓名', 'amount']

        data = [
            {'product': 'A', 'qty': 10},
            {'product': 'B', 'qty': 20},
        ]
        config = {
            'column_fields': ['product', 'qty'],
            'column_labels': ['产品', '数量'],
        }

        result = DataSourceService._transform_result_internal(
            data=data,
            result_type='chart-table',
            tree_config={},
            chart_config=config,
        )

        assert result['header'] == ['产品', '数量']
        assert result['dataset'] == [['A', '10'], ['B', '20']]

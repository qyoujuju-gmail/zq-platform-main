from online_dev.form_data_manager.fd_field_template import collect_fd_fields_from_template


def test_collect_fd_fields_from_custom_block_template():
    html = """
    <fd-field type="input" field="student_no" label="学号"
      rules='[{"required":true,"message":"请输入学号"}]'></fd-field>
    <fd-field type="input" field="phone" label="联系电话"></fd-field>
    """
    fields = collect_fd_fields_from_template(html, table_type='main')
    assert fields == {'student_no', 'phone'}


def test_collect_fd_fields_inside_sub_table():
    html = """
    <fd-field type="sub-table" field="items">
      <fd-field type="input" field="item_name"></fd-field>
    </fd-field>
    """
    main_fields = collect_fd_fields_from_template(html, table_type='main')
    sub_fields = collect_fd_fields_from_template(
        html,
        table_type='sub',
        sub_table_name='items',
    )
    assert main_fields == set()
    assert sub_fields == {'item_name'}

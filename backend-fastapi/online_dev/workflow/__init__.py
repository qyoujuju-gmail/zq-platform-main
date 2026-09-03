"""
工作流引擎模块
"""
try:
    # 触发 handler 注册（__init_subclass__ 机制）
    from online_dev.workflow.node_handlers import start_handler  # noqa: F401
    from online_dev.workflow.node_handlers import approval_handler  # noqa: F401
    from online_dev.workflow.node_handlers import condition_handler  # noqa: F401
    from online_dev.workflow.node_handlers import copy_handler  # noqa: F401
    from online_dev.workflow.node_handlers import end_handler  # noqa: F401
    from online_dev.workflow.node_handlers import parallel_handler  # noqa: F401
    from online_dev.workflow.node_handlers import notification_handler  # noqa: F401
    from online_dev.workflow.node_handlers import email_handler  # noqa: F401
    from online_dev.workflow.node_handlers import data_create_handler  # noqa: F401
    from online_dev.workflow.node_handlers import data_update_handler  # noqa: F401
    from online_dev.workflow.node_handlers import data_read_single_handler  # noqa: F401
    from online_dev.workflow.node_handlers import data_read_multi_handler  # noqa: F401
    from online_dev.workflow.node_handlers import data_delete_handler  # noqa: F401
except ImportError:
    pass

运行演示应用
=============

Penglai SDK提供了多个演示应用程序，展示不同的飞地使用场景。

可用演示
--------

prime演示
~~~~~~~~~

质数计算演示，展示基本的飞地计算功能。

.. code-block:: bash

   cd demo/prime
   make
   sudo ./host

aes演示
~~~~~~~

AES加密演示，展示飞地内的加密操作。

.. code-block:: bash

   cd demo/aes
   make
   sudo ./host

seal演示
~~~~~~~~

数据封存演示，展示安全数据存储功能。

.. code-block:: bash

   cd demo/seal
   make
   sudo ./host

演示代码分析
------------

每个演示都包含主机程序和飞地程序两部分，展示了完整的开发模式。

故障排除
--------

如果遇到问题，请检查：

1. Penglai系统是否正确安装
2. 驱动模块是否正确加载
3. 权限设置是否正确

.. seealso::
   
   - :doc:`development-environment_zh` - 开发环境设置
   - :doc:`api-reference_zh` - API参考手册

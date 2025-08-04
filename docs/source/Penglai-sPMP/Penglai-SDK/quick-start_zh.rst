快速入门
===========

本文档将指导您快速设置和使用Penglai SDK开发您的第一个飞地应用程序。

环境要求
--------

在开始之前，请确保您具备以下条件：

- 支持RISC-V架构的开发环境
- 已安装并配置好的Penglai-Enclave-sPMP系统
- RISC-V交叉编译工具链（riscv64-unknown-linux-gnu-gcc）
- Git工具

获取SDK
-------

首先克隆Penglai SDK仓库：

.. code-block:: bash

   git clone https://github.com/Penglai-Enclave/penglai-sdk.git
   cd penglai-sdk

编译SDK
-------

使用提供的Makefile编译SDK：

.. code-block:: bash

   make

这将编译所有必要的库和演示应用程序。

运行第一个演示
--------------

尝试运行prime演示来验证您的设置：

.. code-block:: bash

   cd demo/prime
   make
   sudo ./host 

该演示展示了飞地中的质数计算，是了解Penglai SDK基本概念的好起点。

开发您的应用程序
----------------

要创建新的飞地应用程序，您可以使用现有演示作为模板：

1. 复制一个演示目录作为起点
2. 修改主机和飞地代码以实现您的逻辑
3. 使用app.mk文件进行编译

.. seealso::
   
   - :doc:`understanding-enclaves_zh` - 深入了解飞地概念
   - :doc:`development-environment_zh` - 开发环境详细设置

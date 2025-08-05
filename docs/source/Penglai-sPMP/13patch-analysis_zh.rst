补丁分析与扩展
===================

蓬莱飞地sPMP项目包括多个关键补丁，这些补丁扩展了功能、修复了问题并改进了与其他系统的集成。本文档分析了这些补丁，解释了何时以及如何使用它们，并提供了创建自定义扩展的指导。

补丁概览
--------

蓬莱在 ``patches/`` 目录中维护了多个重要补丁，每个补丁针对特定的需求或增强：

.. list-table:: 重要补丁列表
   :header-rows: 1
   :widths: 30 15 55

   * - 补丁
     - 发布日期
     - 目的
   * - openEuler-Penglai-supports
     - 2021年7月
     - 蓬莱与openEuler的OpenSBI的核心集成
   * - large-demo-supports
     - 2021年10月
     - 增加大型应用的内存分配大小
   * - sleeping-fix
     - 2024年1月
     - 修复中断上下文中的死锁问题
   * - DKMS支持
     - 2024年3月
     - 添加动态内核模块支持，便于维护

参考：`README.md <https://github.com/Fly0307/Penglai-Enclave-sPMP/blob/opensbi/README.md>`_

OpenEuler集成补丁
-----------------

``openEuler-Penglai-supports-20210707.patch`` 是用于将蓬莱飞地集成到openEuler生态系统中的基础补丁，通过OpenSBI实现。

功能介绍
~~~~~~~~

这个广泛的补丁（在35个文件中插入3,106次）实现了飞地操作所需的核心安全监控功能，包括：

- **安全监控框架**：建立用于安全飞地执行的安全监控基础设施
- **飞地管理**：添加创建、管理和销毁飞地的支持
- **PMP集成**：实现物理内存保护机制以隔离飞地
- **线程管理**：提供飞地内线程操作的功能

该补丁创建了许多新文件，包括 ``include/sm/enclave.h``、``lib/sbi/sm/enclave.c`` 以及针对基于PMP隔离模型的平台特定实现。

.. mermaid::

   graph TD
       A[OpenSBI] --> B[安全监控]
       B --> C[飞地管理]
       B --> D[PMP配置]
       B --> E[线程管理]
       C --> F[创建/销毁飞地]
       C --> G[飞地内存管理]
       D --> H[内存隔离]

参考：`openEuler-Penglai-supports-20210707.patch <https://github.com//Fly0307/Penglai-Enclave-sPMP/blob/opensbi/patches/openEuler-Penglai-supports-20210707.patch>`_

应用场景
~~~~~~~~

在以下情况下应用此补丁：

- 将蓬莱与openEuler环境集成
- 为构建OpenSBI安全飞地支持
- 在openEuler上设置完整的蓬莱生态系统

大型演示支持补丁
----------------

``large-demo-supports-20211026.patch`` 是一个小但重要的补丁，它使内存密集型应用程序（如TensorFlow）能够在飞地内运行。

功能介绍
~~~~~~~~

此补丁对Linux内核的内存管理进行了单一但关键的修改：

- 将 ``mmzone.h`` 中的 ``MAX_ORDER`` 从11增加到18
- 将最大分配大小从2^11页（8MB）更改为2^18页（1GB）
- 在飞地环境中启用大型应用支持

.. mermaid::

   graph LR
       A["MAX_ORDER=11<br>8MB最大"] -- "large-demo-supports补丁" --> B["MAX_ORDER=18<br>1GB最大"]
       B --> C[支持TensorFlow<br>和其他大型应用]

参考：`large-demo-supports-20211026.patch <https://github.com/Fly0307/Penglai-Enclave-sPMP/blob/opensbi/patches/large-demo-supports-20211026.patch>`_

应用场景
~~~~~~~~

在以下情况下应用此补丁：

- 在飞地中运行内存密集型应用程序
- 部署像TensorFlow这样的机器学习工作负载
- 使用默认设置遇到"内存不足"错误

睡眠修复补丁
------------

``sleeping-fix-20240126.patch`` 解决了在分配内存时可能出现的死锁问题。

功能介绍
~~~~~~~~

此补丁进行了几项重要更改：

1. **内存分配更改**：
   - 在各种内存分配函数中用 ``GFP_ATOMIC`` 替换 ``GFP_KERNEL`` 和 ``GFP_HIGHUSER`` 标志
   - 防止在中断上下文中潜在睡眠，可能导致死锁

2. **PMP对齐修复**：
   - 添加 ``ALIGN_UP_POWER_OF_2`` 函数以确保PMP区域的正确对齐
   - 将此对齐应用于安全监控内存区域

3. **锁管理改进**：
   - 调整在飞地创建期间获取大锁的时间
   - 将锁移到潜在睡眠操作之后

4. **构建脚本更新**：
   - 更新构建脚本中的路径以提高兼容性

.. mermaid::

   sequenceDiagram
       participant 飞地驱动
       participant 内核内存管理
       participant OpenSBI

       Note over 飞地驱动,OpenSBI: 补丁前
       飞地驱动->>内核内存管理: __get_free_pages(GFP_HIGHUSER)
       Note right of 内核内存管理: 可能在中断上下文中睡眠！
       内核内存管理-->>飞地驱动: 内存分配
       飞地驱动->>OpenSBI: 配置PMP
       Note right of OpenSBI: PMP配置大小未对齐

       Note over 飞地驱动,OpenSBI: 补丁后
       飞地驱动->>内核内存管理: __get_free_pages(GFP_ATOMIC)
       Note right of 内核内存管理: 从不睡眠！
       内核内存管理-->>飞地驱动: 内存分配
       飞地驱动->>OpenSBI: 配置PMP
       Note right of OpenSBI: PMP配置大小使用ALIGN_UP_POWER_OF_2

参考：`sleeping-fix-20240126.patch <https://github.com/Fly0307/Penglai-Enclave-sPMP/blob/opensbi/patches/sleeping-fix-20240126.patch>`_

应用场景
~~~~~~~~

在以下情况下应用此补丁：

- 在飞地操作期间遇到系统冻结或死锁
- 看到关于在中断上下文中睡眠的内核警告
- 使用强制严格中断处理的最新内核版本

DKMS支持补丁
------------

``add-support-for-DKMS-20240320.patch`` 通过添加动态内核模块支持（DKMS）增强了蓬莱驱动的可维护性。

功能介绍
~~~~~~~~

此补丁通过两项主要更改引入DKMS支持：

1. **Makefile更新**：
   - 用动态内核版本检测替换硬编码的内核路径
   - 使用 ``uname -r`` 确定运行中的内核版本
   - 删除架构特定标志以实现更广泛的兼容性

2. **DKMS配置**：
   - 创建一个新的 ``dkms.conf`` 文件，包含包信息
   - 设置内核更新时自动重建模块
   - 配置模块安装路径和参数

.. mermaid::

   graph TD
       A[内核更新] --> B[DKMS检测到变化]
       B --> C[自动重建蓬莱驱动]
       C --> D[为新内核安装蓬莱驱动]
       D --> E[系统继续支持飞地工作]

参考：`add-support-for-DKMS-20240320.patch <https://github.com/Fly0307/Penglai-Enclave-sPMP/blob/opensbi/patches/add-support-for-DKMS-20240320.patch>`_

应用场景
~~~~~~~~

在以下情况下应用此补丁：

- 使用频繁内核更新的系统
- 在手动驱动重建不切实际的环境中部署蓬莱
- 设置自动化系统维护工作流

在应用此补丁后，使用以下命令将蓬莱驱动注册到DKMS：

.. code-block:: bash

   sudo dkms add ./penglai-enclave-driver
   sudo dkms install penglai/1.0

创建自定义扩展
--------------

扩展蓬莱功能通常需要创建自定义补丁。以下是一个创建有效扩展的structured方法：

1. 确定扩展目标
~~~~~~~~~~~~~~~

首先确定需要修改的组件：

- **内核驱动**：修改 ``penglai-enclave-driver/`` 文件以处理用户-内核交互
- **OpenSBI**：扩展 ``opensbi-*/lib/sbi/sm/`` 以增强安全监控功能
- **内存管理**：调整内核头文件中的参数以优化资源分配

2. 创建您的补丁
~~~~~~~~~~~~~~~

按照以下步骤创建结构良好的补丁：

1. 复制原始源树
2. 对副本进行修改
3. 生成补丁文件：

   .. code-block:: bash

      git diff --no-prefix > my-custom-extension.patch

4. 通过将其应用到干净的源树来测试补丁

3. 常见扩展场景
~~~~~~~~~~~~~~~

.. list-table:: 扩展类型和修改文件
   :header-rows: 1
   :widths: 20 40 40

   * - 扩展类型
     - 修改文件
     - 考虑事项
   * - 新飞地功能
     - ``include/sm/enclave.h``, ``lib/sbi/sm/enclave.c``
     - 安全影响，性能影响
   * - 内存优化
     - ``mmzone.h``, ``penglai-enclave-page.c``
     - 系统稳定性，分配模式
   * - 与其他服务的集成
     - ``penglai-enclave-ioctl.c``
     - API兼容性，安全边界

4. 提交扩展
~~~~~~~~~~~

如果您开发了有用的扩展，请考虑将其贡献回项目：

1. 确保您的补丁符合现有代码风格
2. 添加详尽的文档，解释目的和好处
3. 包含演示功能性的测试用例
4. 向主蓬莱存储库提交拉取请求

结论
----

蓬莱补丁系统提供了一个灵活的机制，用于扩展和自定义飞地功能。通过了解可用的补丁以及如何创建新补丁，您可以根据特定需求调整蓬莱，同时保持与核心系统的兼容性。

无论您是与openEuler集成、优化大型应用、修复系统稳定性问题，还是通过DKMS改进维护，补丁系统都提供了一种结构化的方法来扩展蓬莱的能力。

.. seealso::
   
   - :doc:`11-version-compatibility_zh` - 版本兼容性信息
   - :doc:`9-penglai-enclave-driver_zh` - 驱动程序详细信息
   - :doc:`8-opensbi-integration_zh` - OpenSBI集成指南

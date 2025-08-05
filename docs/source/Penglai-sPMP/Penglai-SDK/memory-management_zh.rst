内存管理
===========

内存管理是Penglai SDK中基于飞地的应用程序的一个关键方面。本指南解释了飞地内外内存的工作原理，如何分配和访问不同的内存区域，以及安全内存管理的最佳实践。

Penglai飞地系统遵循结构化的内存布局，以确保隔离和安全。理解这种布局对于有效开发飞地应用程序至关重要。

.. code-block::

    /***********************/  /*0x1000000000 + 2*4096*/
    /*    未受信任内存    */
    /***********************/  /*0x1000000000*/
    /*                     */
    /***********************/  /*brk + 16*4096*/
    /*        堆         */
    /***********************/  /*brk*/
    /*      代码和数据    */
    /***********************/  /*0x1000*/

此布局显示了Penglai飞地内内存的组织方式：

- **代码和数据**：从地址 ``0x1000`` 开始，包含飞地可执行文件和静态数据
- **堆**：从程序断点（ ``brk`` ）开始向上增长，用于动态内存分配
- **未受信任内存**：位于较高地址，用于飞地与宿主之间的通信

参考：`eapp.h#L4-L15 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/eapp.h#L4-L15>`_

内存类型及其用途
-----------------

飞地内部内存
^^^^^^^^^^^^^

飞地内部内存包括代码、数据和堆部分。这部分内存受飞地安全机制保护，宿主应用程序或其他飞地无法访问。

在飞地内进行动态内存分配时，可以使用标准C库函数：

.. code-block:: c

    char *ptr = (char*)malloc(0x100);  // 在堆上分配256字节
    free(ptr);  // 释放分配的内存

堆内存由飞地内部的内存分配器管理，该分配器基于Penglai SDK中的musl C库实现。

未受信任内存
^^^^^^^^^^^^^

未受信任内存作为飞地与宿主应用程序之间的共享区域。它适用于：

- 在宿主和飞地之间传递数据
- 处理不适合飞地内存的大型数据集
- 实现OCALL功能

从飞地内访问未受信任内存：

.. code-block:: c

    // 从飞地参数中访问未受信任内存指针和大小
    unsigned long untrusted_ptr = get_untrusted_mem_ptr(args);
    unsigned long untrusted_size = get_untrusted_mem_size(args);

宿主端的内存管理
-----------------

为飞地分配内存
^^^^^^^^^^^^^^^

创建飞地时，宿主应用程序需要指定内存参数，如栈大小和未受信任内存大小：

.. code-block:: c

    struct enclave_args args;
    enclave_param_init(&args);  // 使用默认值初始化
     
    // 可选自定义内存参数
    args.stack_size = 0x100000;  // 设置1MB栈大小
     
    // 为飞地分配未受信任内存
    void* untrusted_mem = alloc_untrusted_mem(&args, 0x200000);  // 2MB未受信任内存

``enclave_param_init`` 函数设置内存参数的默认值：

- 默认栈大小：由 ``DEFAULT_STACK_SIZE`` 定义
- 默认未受信任内存地址：从 ``DEFAULT_UNTRUSTED_PTR`` 开始
- 默认未受信任内存大小：设置为 ``DEFAULT_UNTRUSTED_SIZE``

参考：[param.c], [param.h]

未受信任内存分配
^^^^^^^^^^^^^^^^^

Penglai SDK中的 ``alloc_untrusted_mem`` 函数为飞地使用分配未受信任内存：

.. mermaid::

    sequenceDiagram
        participant 宿主应用程序
        participant Penglai SDK
        participant 操作系统

        宿主应用程序->>Penglai SDK: 调用 alloc_untrusted_mem(args, size)
        Penglai SDK->>Penglai SDK: 将大小对齐到4KB边界
        Penglai SDK->>Penglai SDK: 锁定互斥锁
        Penglai SDK->>操作系统: mmap(current_untrusted_ptr, size + DEFAULT_UNTRUSTED_SIZE)
        操作系统-->>Penglai SDK: 返回映射内存地址
        Penglai SDK->>Penglai SDK: 使用内存信息更新 enclave_args
        Penglai SDK->>Penglai SDK: 更新 current_untrusted_ptr
        Penglai SDK->>Penglai SDK: 解锁互斥锁
        Penglai SDK->>Penglai SDK: 将内存初始化为零
        Penglai SDK-->>宿主应用程序: 返回未受信任内存指针

实现的关键点：

- 内存对齐到4KB页面，以兼容硬件保护
- 使用互斥锁确保线程安全
- 使用 ``mmap`` 分配内存，标志为 ``PROT_READ | PROT_WRITE`` 和 ``MAP_PRIVATE | MAP_ANON``
- 一部分内存（ ``DEFAULT_UNTRUSTED_SIZE`` ）保留用于系统调用
- 分配的内存初始化为零以提高安全性

参考：`param.c#L17-L46 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/src/param.c#L17-L46>`_

飞地内的内存管理
-----------------

高效使用堆
^^^^^^^^^^^

在飞地内处理内存时，请记住以下最佳实践：

1. **释放所有分配的内存**：始终匹配 ``malloc`` 调用和 ``free`` 调用，防止内存泄漏
2. **处理内存错误**：在使用分配的内存之前检查 ``malloc`` 是否返回NULL
3. **合理分配大小**：仅分配所需内存，以减少飞地内存占用
4. **避免过度碎片化**：尽可能将相关分配分组，并考虑特殊用途的自定义分配器

示例代码展示了正确的内存管理，包括分配和释放：

.. code-block:: c

    char *ptr = (char*)malloc(0x100);
    // 使用内存
    free(ptr);  // 使用完毕后释放内存

使用未受信任内存
^^^^^^^^^^^^^^^^^

在使用未受信任内存进行宿主-飞地通信时：

1. **大小验证**：始终检查数据是否适合分配的未受信任内存区域
2. **数据验证**：在处理之前验证所有来自未受信任内存的数据
3. **安全复制**：将敏感信息从未受信任内存复制到受信任内存进行处理
4. **最小化数据暴露**：仅在未受信任内存中放置必要数据

访问和使用未受信任内存的示例：

.. code-block:: c

    // 获取未受信任内存信息
    unsigned long untrusted_ptr = get_untrusted_mem_ptr(args);
    unsigned long untrusted_size = get_untrusted_mem_size(args);
     
    // 在访问前验证大小
    if (data_size <= untrusted_size) {
        // 处理 untrusted_ptr 处的数据
        // ...
    }

参考：`eapp.h#L18-L19 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/eapp.h#L18-L19>`_

内存相关结构
-------------

Penglai SDK使用多个结构来管理飞地内存：

.. list-table::
   :widths: 25 15 60
   :header-rows: 1

   * - 结构
     - 描述
     - 关键内存字段
   * - ``struct PLenclave``
     - 主要飞地表示
     - 包含用户参数，包括内存设置
   * - ``struct penglai_enclave_user_param``
     - 飞地用户参数
     - ``stack_size``, ``untrusted_mem_ptr``, ``untrusted_mem_size``, ``ocall_buf_size``
   * - ``struct enclave_args``
     - 飞地创建参数
     - ``stack_size``, ``untrusted_mem_ptr``, ``untrusted_mem_size``

这些结构在飞地创建过程中一起使用，以定义内存布局和分配。

参考：`penglai-enclave.h#L21-L28 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/penglai-enclave.h#L21-L28>`_, `param.h#L81-L91 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/param.h#L81-L91>`_, `param.h#L100-L105 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/param.h#L100-L105>`_

内存管理的安全考虑
-------------------

内存安全对飞地应用程序至关重要。请记住以下原则：

1. **清零敏感数据**：在释放包含敏感数据的内存前将其清零
2. **防止缓冲区溢出**：对所有缓冲区操作进行适当的边界检查
3. **验证未受信任输入**：不要未经验证就信任来自未受信任内存的数据
4. **避免内存时序攻击**：注意通过内存访问模式可能产生的侧信道攻击
5. **最小化TCB大小**：尽可能减小飞地的内存占用

结论
-----

有效的内存管理对于使用Penglai SDK构建安全和高效的飞地应用程序至关重要。通过理解内存布局、为不同目的使用适当的内存区域，并遵循安全最佳实践，您可以创建既保持飞地提供的安全保证，又高效利用系统资源的应用程序。

请记住，飞地的内存是其最重要的安全边界——通过验证输入、正确管理分配和保护敏感数据免受未受信任组件的暴露，谨慎对待它。

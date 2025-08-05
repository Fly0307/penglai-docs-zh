宿主与飞地交互
==============

蓬莱飞地提供了一个安全的执行环境，可以将敏感代码和数据与系统的其余部分隔离开来。有效使用飞地的关键在于理解宿主应用程序如何与飞地代码交互。本文档解释了宿主应用程序与蓬莱飞地之间的通信机制、生命周期管理以及数据交换模式。

飞地交互概述
------------

宿主应用程序与飞地之间的交互遵循一个定义好的生命周期，包含几个关键操作：

.. mermaid::

   sequenceDiagram
       participant Host as 宿主
       participant Driver as 驱动
       participant Enclave as 飞地

       Host->>Host: 初始化 Plenclave 结构
       Host->>Driver: 创建飞地 (IOCTL)
       Driver->>Enclave: 初始化飞地环境
       Driver-->>Host: 返回飞地 ID
       Host->>Driver: 运行飞地 (IOCTL)
       Driver->>Enclave: 将控制权转移给飞地代码
       Enclave-->>Driver: OCALL (可选)
       Driver-->>Host: 返回处理 OCALL
       Host-->>Driver: 恢复飞地 (IOCTL)
       Driver-->>Enclave: 继续执行
       Enclave-->>Driver: 返回控制权
       Driver-->>Host: 从运行返回
       Host->>Driver: 销毁飞地 (IOCTL)
       Driver->>Enclave: 清理飞地资源

初始化与创建
^^^^^^^^^^^^

要创建飞地，宿主应用程序首先初始化一个 ``PLenclave`` 结构，然后调用创建函数并传入一个 ELF 二进制文件：

.. code-block:: c

   struct PLenclave 飞地;
   struct enclave_args 参数; 
   
   // 初始化飞地结构
   PLenclave_init(&飞地);
   enclave_param_init(&参数); 
   
   // 设置创建参数
   参数.untrusted_mem_size = DEFAULT_UNTRUSTED_SIZE;
   参数.untrusted_mem_ptr = 0; 
   
   // 使用 ELF 文件创建飞地
   if (PLenclave_create(&飞地, enclaveFile, &参数) < 0) {
       printf("飞地创建失败\n");
       return -1;
   }

``PLenclave_init`` 函数打开蓬莱设备（``/dev/penglai_enclave_dev``）并初始化结构字段。``PLenclave_create`` 函数通过 IOCTL 调用将飞地 ELF 二进制文件和参数发送给蓬莱驱动。

参考：`penglai-enclave.c#L3-L12 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/src/penglai-enclave.c#L3-L12>`_ , `penglai-enclave.c#L20-L53 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/src/penglai-enclave.c#L20-L53>`_

运行飞地
^^^^^^^^

一旦创建，飞地可以通过 ``PLenclave_run`` 函数执行：

.. code-block:: c

   // 运行飞地
   int ret = PLenclave_run(&飞地);

此函数将控制权转移给飞地代码，飞地从其代码中定义的 ``EAPP_ENTRY`` 宏入口点开始执行。飞地继续运行，直到它：

- 完成执行并返回
- 进行 OCALL（调用宿主）
- 遇到异常

参考：`penglai-enclave.c#L55-L67 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/src/penglai-enclave.c#L55-L67>`_ , `eapp.h#L17-L20 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/eapp.h#L17-L20>`_

宿主与飞地之间的数据交换
^^^^^^^^^^^^^^^^^^^^^^^^

宿主与飞地之间的通信通过一个称为"不可信内存"的共享内存区域进行。这是一个双方都可以访问的指定区域。

设置共享内存
~~~~~~~~~~~~

.. code-block:: c

   // 为数据交换分配不可信内存
   uint8_t* untrusted_mem_extent = (uint8_t*)malloc(DEFAULT_UNTRUSTED_SIZE); 
   
   // 将不可信内存指针传递给飞地
   飞地.user_param.untrusted_mem_ptr = (unsigned long)untrusted_mem_extent;
   飞地.user_param.untrusted_mem_size = DEFAULT_UNTRUSTED_SIZE;

不可信内存区域用于向飞地传递输入参数并接收输出结果。

参考：`hello_arguement/host/host.c#L21-L27 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/hello_arguement/host/host.c#L21-L27>`_

传递参数
~~~~~~~~

如 ``hello_arguement`` 示例所示，参数通常通过结构体通过不可信内存传递：

.. code-block:: c

   // 在宿主中准备输入数据结构
   get_name_t 参数;
   参数.A = 1;
   参数.B = 2; 
   
   // 复制到不可信内存
   memcpy(untrusted_mem_extent, &参数, sizeof(参数)); 
   
   // 运行飞地
   PLenclave_run(&飞地); 
   
   // 读取飞地执行后的结果
   get_name_t *结果 = (get_name_t *)untrusted_mem_extent;
   printf("1 + 2 = %d\n", 结果->C);

在飞地内部，代码将访问此共享内存，处理输入数据，并写回结果：

.. code-block:: c

   // 在飞地代码内部
   get_name_t *args = (get_name_t *)untrusted_ptr;
   args->C = args->A + args->B;
   strcpy(args->enclave_name, "我的安全飞地");

这种模式实现了双向通信，而不损害飞地的隔离性。

参考：`hello_arguement/host/host.c#L13-L38 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/hello_arguement/host/host.c#L13-L38>`_

飞地到宿主的调用（OCALL）
^^^^^^^^^^^^^^^^^^^^^^^^^

飞地通常需要调用宿主函数以执行需要访问系统资源的操作。这些称为 OCALL（出站调用）。蓬莱定义了多种 OCALL 类型：

.. code-block:: c

   #define OCALL_NR_WRITE           64
   #define OCALL_MEMORY_EXTEND      2001
   #define OCALL_MEMORY_FREE        2002
   #define OCALL_SYSCALL            2003
   #define OCALL_CACHE_BINDING      2004
   #define OCALL_CACHE_UNBINDING    2005

当飞地进行 OCALL 时，控制权返回到宿主，并指示 OCALL 类型。宿主处理 OCALL，然后使用 ``PLenclave_resume`` 恢复飞地。

参考：`ocall.h#L3-L15 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/ocall.h#L3-L15>`_

验证
^^^^

验证允许远程方验证飞地的身份和完整性。蓬莱通过 ``PLenclave_attest`` 函数提供验证：

.. code-block:: c

   // 使用随机数生成验证
   PLenclave_attest(&飞地, NONCE); 
   
   // 访问验证报告
   unsigned char *hash = 飞地.attest_param.report.enclave.hash;

验证过程生成一个包含飞地度量（哈希）、签名和其他安全相关信息的加密报告。此报告可用于向远程方证明飞地是真实的且未被篡改。

参考：`penglai-enclave.c#L82-L95 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/src/penglai-enclave.c#L82-L95>`_ , `host/host.c#L52-L54 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/host/host.c#L52-L54>`_

管理飞地生命周期
^^^^^^^^^^^^^^^^

蓬莱提供了其他函数来管理飞地生命周期：

- **停止**：暂时停止飞地执行

  .. code-block:: c

     PLenclave_stop(&飞地);

- **恢复**：在停止或 OCALL 后继续执行

  .. code-block:: c

     PLenclave_resume(&飞地);

- **销毁**：终止飞地并释放其资源

  .. code-block:: c

     PLenclave_destroy(&飞地);

- **最终化**：清理宿主端资源

  .. code-block:: c

     PLenclave_finalize(&飞地);

正确管理飞地资源非常重要，不再需要时应销毁飞地并最终化宿主结构。

参考：`penglai-enclave.c#L69-L80 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/src/penglai-enclave.c#L69-L80>`_ , `penglai-enclave.c#L98-L120 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/src/penglai-enclave.c#L98-L120>`_ , `penglai-enclave.c#L14-L18 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/src/penglai-enclave.c#L14-L18>`_

最佳实践
--------

在设计宿主-飞地交互时：

1. **最小化转换**：每次飞地入口/出口（ECALL/OCALL）都会因上下文切换而产生性能开销。
2. **优化数据交换**：尽可能批量传输数据，而不是进行多次小传输。
3. **验证输入**：在飞地内使用不可信内存中的数据前始终进行验证。
4. **处理错误**：检查所有飞地操作的返回值并实现适当的错误处理。
5. **释放资源**：不再需要时始终销毁飞地并释放相关资源。

通过理解这些交互模式，您可以构建有效地利用蓬莱飞地技术的同时保持良好性能和安全性的安全应用程序。

下一步
------

现在您已经了解宿主和飞地代码如何交互，您可能想要：

- 了解更多关于 :doc:`parameter-passing_zh` 复杂数据结构的内容
- 探索 :doc:`memory-management_zh` 以高效使用资源
- 了解 :doc:`attestation-mechanisms_zh` 以进行远程验证

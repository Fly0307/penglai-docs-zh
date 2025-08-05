宿主与飞地交互
==============

蓬莱飞地提供了一个安全的执行环境，可以将敏感代码和数据与系统的其余部分隔离开来。有效使用飞地的关键在于理解宿主应用程序如何与飞地代码交互。本文档解释了宿主应用程序与蓬莱飞地之间的通信机制、生命周期管理以及数据交换模式。

飞地交互概述
------------

宿主应用程序与飞地之间的交互遵循一个定义好的生命周期，包含几个关键操作：

初始化与创建
^^^^^^^^^^^^

要创建飞地，宿主应用程序首先初始化一个 ``PLenclave`` 结构，然后调用创建函数并传入一个 ELF 二进制文件：

.. code-block:: c

   struct PLenclave enclave;
   struct enclave_args args; 
   
   // 初始化飞地结构
   PLenclave_init(&enclave);
   enclave_param_init(&args); 
   
   // 设置创建参数
   args.untrusted_mem_size = DEFAULT_UNTRUSTED_SIZE;
   args.untrusted_mem_ptr = 0; 
   
   // 使用 ELF 文件创建飞地
   if (PLenclave_create(&enclave, enclaveFile, &args) < 0) {
       printf("飞地创建失败\n");
       return -1;
   }

``PLenclave_init`` 函数打开蓬莱设备（``/dev/penglai_enclave_dev``）并初始化结构字段。``PLenclave_create`` 函数通过 IOCTL 调用将飞地 ELF 二进制文件和参数发送给蓬莱驱动。

运行飞地
^^^^^^^^

一旦创建，飞地可以通过 ``PLenclave_run`` 函数执行：

.. code-block:: c

   // 运行飞地
   int ret = PLenclave_run(&enclave);

此函数将控制权转移给飞地代码，飞地从其代码中定义的 ``EAPP_ENTRY`` 宏入口点开始执行。飞地继续运行，直到它：

- 完成执行并返回
- 进行 OCALL（调用宿主）
- 遇到异常

宿主与飞地之间的数据交换
^^^^^^^^^^^^^^^^^^^^^^^^

宿主与飞地之间的通信通过一个称为"不可信内存"的共享内存区域进行。这是一个双方都可以访问的指定区域。

设置共享内存
~~~~~~~~~~~~

.. code-block:: c

   // 为数据交换分配不可信内存
   uint8_t* untrusted_mem_extent = (uint8_t*)malloc(DEFAULT_UNTRUSTED_SIZE); 
   
   // 将不可信内存指针传递给飞地
   enclave.user_param.untrusted_mem_ptr = (unsigned long)untrusted_mem_extent;
   enclave.user_param.untrusted_mem_size = DEFAULT_UNTRUSTED_SIZE;

不可信内存区域用于向飞地传递输入参数并接收输出结果。

传递参数
~~~~~~~~

宿主和飞地之间的参数传递遵循以下模式：

.. code-block:: c

   // 宿主端：设置输入参数
   typedef struct {
       int command;
       char data[256];
   } enclave_input_t;
   
   enclave_input_t input = {.command = 1, .data = "Hello from host"};
   memcpy(untrusted_mem_extent, &input, sizeof(input));
   
   // 运行飞地
   PLenclave_run(&enclave);
   
   // 读取结果
   enclave_output_t *output = (enclave_output_t *)untrusted_mem_extent;
   printf("飞地返回: %s\n", output->result);

飞地到宿主的调用（OCALL）
^^^^^^^^^^^^^^^^^^^^^^^^^

飞地可以通过OCALL机制调用宿主功能。当飞地需要访问系统资源或外部服务时，这非常有用：

.. code-block:: c

   // 在飞地内部
   int ocall_result = EAPP_OCALL(OCALL_PRINT, "Message from enclave");

OCALL机制允许飞地请求宿主执行特定操作，同时保持安全边界。

验证
^^^^

在运行飞地之前，您可能想要验证其完整性：

.. code-block:: c

   // 可选：验证飞地
   struct report_t report;
   if (PLenclave_attest(&enclave, &report) < 0) {
       printf("飞地验证失败\n");
       return -1;
   }

验证过程确保飞地没有被篡改并且是可信的。

管理飞地生命周期
^^^^^^^^^^^^^^^^

完整的飞地生命周期管理包括创建、运行、暂停/恢复和销毁：

.. code-block:: c

   // 创建飞地
   PLenclave_create(&enclave, enclaveFile, &args);
   
   // 运行飞地
   PLenclave_run(&enclave);
   
   // 如果需要，可以恢复执行
   PLenclave_resume(&enclave);
   
   // 完成后销毁飞地
   PLenclave_destroy(&enclave);

最佳实践
--------

在实现宿主-飞地交互时，请遵循以下最佳实践：

1. **验证所有输入**：在飞地内始终验证来自不可信内存的数据
2. **最小化攻击面**：只在飞地内实现安全关键功能
3. **安全的内存管理**：小心处理共享内存区域
4. **错误处理**：实施健壮的错误处理机制
5. **定期验证**：在关键操作前验证飞地状态

下一步
------

了解了宿主-飞地交互的基础知识后，您可以：

1. 探索更复杂的数据交换模式
2. 实现自定义OCALL处理程序
3. 集成验证和密封功能
4. 优化性能和内存使用

.. seealso::
   
   - :doc:`parameter-passing_zh` - 参数传递详解
   - :doc:`understanding-enclaves_zh` - 理解飞地
   - :doc:`security-model_zh` - 安全模型

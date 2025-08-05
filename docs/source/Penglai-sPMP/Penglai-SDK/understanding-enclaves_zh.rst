理解飞地
========

飞地是隔离的执行环境，旨在保护敏感代码和数据，甚至防止来自操作系统等特权软件的侵害。在本指南中，我们将探讨蓬莱飞地的工作原理、其架构以及如何构建利用其安全特性的应用程序。

飞地是内存中的一个受保护区域，即使在存在特权攻击者的情况下，也能为代码和数据提供 **机密性** 和 **完整性** 保证。可以将飞地视为系统内的一个安全保险库，在其中可以执行敏感操作而不泄露其秘密。

蓬莱为RISC-V架构实现飞地，使用物理内存保护（PMP）创建硬件强制的隔离边界。这种方法确保：

1. 在飞地内运行的代码受到外部观察和篡改的保护
2. 在飞地内处理的数据保持机密
3. 飞地执行状态得到保留和保护

参考：`README.md <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/README.md>`_

飞地生命周期
------------

了解飞地的生命周期对于开发安全应用程序的开发者至关重要。让我们逐步了解关键阶段：

.. mermaid::

   sequenceDiagram
       participant 主机应用程序
       participant 操作系统
       participant 安全监控器
       participant 飞地

       主机应用程序->>操作系统: 打开设备 (/dev/penglai_enclave_dev)
       主机应用程序->>操作系统: 创建飞地 (ioctl)
       操作系统->>安全监控器: 创建飞地
       安全监控器->>飞地: 初始化内存和状态
       安全监控器-->>主机应用程序: 返回飞地ID
       主机应用程序->>操作系统: 运行飞地 (ioctl)
       操作系统->>安全监控器: 切换到飞地
       安全监控器->>飞地: 跳转到入口点
       飞地->>飞地: 执行受保护代码
       飞地->>安全监控器: 返回到主机
       安全监控器->>操作系统:处理退出
       操作系统->>主机应用程序: 返回控制权
       主机应用程序->>操作系统: 销毁飞地 (ioctl)
       操作系统->>安全监控器: 清理飞地
       安全监控器->>安全监控器: 释放资源

1. 创建
^^^^^^^

主机应用程序通过加载包含可信代码的ELF二进制文件来创建飞地：

.. code-block:: c

   struct PLenclave* enclave = malloc(sizeof(struct PLenclave));
   struct enclave_args* params = malloc(sizeof(struct enclave_args));
   PLenclave_init(enclave);
   enclave_param_init(params);
    
   // 加载飞地ELF文件
   struct elf_args* enclaveFile = malloc(sizeof(struct elf_args));
   elf_args_init(enclaveFile, eappfile);
    
   // 创建飞地
   PLenclave_create(enclave, enclaveFile, params);

创建过程包括：

- 从ELF文件加载飞地代码和数据
- 为飞地分配受保护内存
- 设置初始飞地状态

参考：`demo/host/host.c <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/host/host.c>`_

2. 验证（可选）
^^^^^^^^^^^^^^^

创建后，主机可以请求验证以确认飞地的身份和完整性：

.. code-block:: c

   PLenclave_attest(enclave, NONCE);

这将生成包含飞地度量的加密报告，允许主机验证已加载的正确代码未被篡改。

3. 执行
^^^^^^^

主机使用以下方式启动飞地执行：

.. code-block:: c

   PLenclave_run(enclave);

飞地从其入口点（标记为 ``EAPP_ENTRY``）开始执行。当飞地完成操作时，它使用 ``EAPP_RETURN`` 返回到主机。

4. 销毁
^^^^^^^

当飞地不再需要时，主机将其销毁：

.. code-block:: c

   PLenclave_destroy(enclave);
   PLenclave_finalize(enclave);

这将释放与飞地相关的所有资源。
参考：`lib/host/include/penglai-enclave.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/penglai-enclave.h>`_

飞地内存布局
------------

飞地内存组织以隔离敏感代码和数据：

.. code-block:: text

   /***********************/  /*高地址*/
   /*    非受信内存    */  /* 用于主机-飞地通信的共享内存 */
   /***********************/  /*0x1000000000*/
   /*                     */
   /***********************/  /*brk + 16*4096*/
   /*        堆         */  /* 飞地内的动态内存分配 */
   /***********************/  /*brk*/
   /*      代码与数据    */  /* 飞地程序代码和静态数据 */
   /***********************/  /*0x1000*/

内存布局包括：

- **代码与数据**：包含飞地的程序代码和静态数据
- **堆**：用于飞地内的动态内存分配
- **非受信内存**：与主机通信的共享区域

参考：`lib/app/include/eapp.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/eapp.h>`_

编程飞地
--------

主机端编程
^^^^^^^^^^

主机应用程序管理飞地生命周期并与飞地通信：

.. code-block:: c

   // 初始化飞地结构
   struct PLenclave* enclave = malloc(sizeof(struct PLenclave));
   struct enclave_args* params = malloc(sizeof(struct enclave_args));
   PLenclave_init(enclave);
   enclave_param_init(params);
    
   // 加载飞地二进制文件
   struct elf_args* enclaveFile = malloc(sizeof(struct elf_args));
   elf_args_init(enclaveFile, eappfile);
    
   // 创建并运行飞地
   if(PLenclave_create(enclave, enclaveFile, params) < 0) {
       printf("创建飞地失败\n");
   } else {
       PLenclave_run(enclave);
   }
    
   // 清理
   PLenclave_finalize(enclave);
   enclave_param_destroy(params);
   free(enclave);
   free(params);

飞地端编程
^^^^^^^^^^

飞地代码必须遵循特定模式：

.. code-block:: c

   #include "eapp.h"
   #include "print.h"
    
   int process_data(int input) {
       // 在飞地内进行安全处理
       return input * 2;
   }
    
   int EAPP_ENTRY main() {
       unsigned long * args;
       EAPP_RESERVE_REG;
       
       eapp_print("飞地正在运行\n");
       
       int result = process_data(42);
       
       EAPP_RETURN(result);
   }

关键元素包括：

- **EAPP_ENTRY**：标记飞地入口点
- **EAPP_RESERVE_REG**：保存寄存器状态
- **eapp_print**：用于调试输出的安全打印函数
- **EAPP_RETURN**：从飞地返回到主机

参考：`demo/prime/prime.c <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/prime/prime.c>`_

主机-飞地通信
-------------

主机与飞地之间的通信通过共享的非受信内存区域进行：

向飞地传递参数
^^^^^^^^^^^^^^

.. code-block:: c

   // 在主机端
   get_name_t arguement;
   arguement.A = 1;
   arguement.B = 2;
    
   // 复制到非受信共享内存
   uint8_t* untrusted_mem_extent = (uint8_t*)malloc(DEFAULT_UNTRUSTED_SIZE);
   memcpy(untrusted_mem_extent, &arguement, sizeof(arguement));
    
   // 设置内存共享
   enclave->user_param.untrusted_mem_ptr = (unsigned long)untrusted_mem_extent;
   enclave->user_param.untrusted_mem_size = DEFAULT_UNTRUSTED_SIZE;
    
   // 运行飞地
   PLenclave_run(enclave);
    
   // 获取飞地返回后的结果
   get_name_t *args_after_run = (get_name_t *)untrusted_mem_extent;
   printf("1 + 2 = %d\n", args_after_run->C);

参考：`demo/hello_arguement/host/host.c <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/hello_arguement/host/host.c>`_

在飞地内处理参数
^^^^^^^^^^^^^^^^

.. code-block:: c

   // 在飞地内
   get_name_t arguement_protected;
    
   // 从非受信内存复制到飞地内存（对安全很重要！）
   memcpy(&arguement_protected, (const void *)DEFAULT_UNTRUSTED_PTR, sizeof(get_name_t));
    
   // 在飞地内安全处理
   eapp_print("参数 A: %d, 参数 B:%d\n", arguement_protected.A, arguement_protected.B);
   arguement_protected.C = arguement_protected.A + arguement_protected.B;
    
   // 将结果写回非受信内存
   memcpy((void *)DEFAULT_UNTRUSTED_PTR, &arguement_protected, sizeof(get_name_t));

参考：`demo/hello_arguement/enclave/prime.c <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/hello_arguement/enclave/prime.c>`_

安全考虑
--------

在开发飞地时，请牢记以下安全原则：

1. **信任边界**：始终将主机环境视为不受信任。验证所有来自飞地外的输入。
2. **最小化TCB**：尽可能保持受信任计算基础（在飞地中运行的代码）最小，以减少攻击面。
3. **内存复制**：始终显式地在非受信和受信内存区域之间复制数据，切勿直接在非受信内存上操作。
4. **侧信道意识**：注意侧信道攻击可能会从飞地泄露信息。在处理敏感信息时避免数据依赖操作。
5. **验证**：使用验证来确认飞地的身份和完整性，然后再向其发送敏感信息。

构建您的第一个飞地
------------------

要创建您自己的飞地应用程序，通常需要：

1. **飞地代码**：
   
   - 在C文件中定义飞地逻辑
   - 包含带有 ``EAPP_ENTRY`` 的入口点
   - 使用如 ``eapp_print`` 的飞地特定函数进行输出
   - 使用 ``EAPP_RETURN`` 返回值

2. **主机应用程序**：
   
   - 使用蓬莱API创建和管理飞地
   - 在非受信共享内存中准备输入
   - 运行飞地并检索输出

3. **构建设置**：
   
   - 为您的飞地和主机创建Makefile
   - 使用提供的SDK规则正确编译和链接
   - 按照demo目录中的模式进行结构设计

有关完整示例，请查看SDK中的演示，特别是"prime"和"hello_arguement"示例，它们展示了基本的飞地功能以及主机-飞地通信。

高级主题
--------

随着您对蓬莱飞地越来越熟悉，探索这些高级功能：

- **多线程飞地**：并发运行多个飞地实例
- **数据密封**：保护飞地外的持久存储数据
- **远程验证**：向远程方证明飞地身份
- **加密服务**：在飞地内使用硬件支持的加密

每个主题都基于本指南涵盖的基础知识，并支持更复杂的安全应用程序。

结论
----

飞地提供了强大的安全原语，用于保护敏感代码和数据。通过理解飞地生命周期、内存模型和编程模式，您可以在敌对环境中构建保持安全保证的应用程序。

蓬莱的RISC-V实现将这些安全优势带入开放的RISC-V生态系统，使基于开源硬件的新一代安全应用程序成为可能。

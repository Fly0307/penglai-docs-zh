Penglai飞地驱动
===============

蓬莱飞地驱动程序在RISC-V平台中充当用户应用程序与蓬莱飞地安全监控器之间的关键桥梁。本文档为开发者提供了对驱动程序架构、功能和用法模式的全面理解。

概述
----

蓬莱飞地驱动程序是一个内核模块，使应用程序能够在RISC-V处理器上创建和管理安全飞地。它为应用程序提供了一个标准化的接口，通过IOCTL命令与飞地子系统交互，抽象了通过SBI调用与安全监控器（SM）的复杂底层交互。

驱动程序处理关键的飞地生命周期操作，包括飞地的创建、执行、验证和销毁，以及安全飞地的内存管理。

架构概述
--------

驱动程序采用分层架构，包括：

.. mermaid::

   graph TD
       subgraph 驱动程序组件
           IOCTL接口
           飞地生命周期管理
           内存管理
           ELF加载器
       end

       用户应用程序 -->|IOCTL| 蓬莱飞地驱动程序
       蓬莱飞地驱动程序 -->|SBI调用| OpenSBI/安全监控器
       蓬莱飞地驱动程序 --> 内核内存
       OpenSBI/安全监控器 -->|安全操作| 飞地执行环境

       style 驱动程序组件 fill:#f9f,stroke:#333,stroke-width:2px

驱动程序注册为一个杂项设备（ ``/dev/penglai_enclave_dev`` ），用户应用程序可以通过IOCTL命令打开并与之交互。内部，驱动程序维护数据结构以跟踪飞地实例，并通过SBI调用与安全监控器通信。

核心数据结构
------------

飞地结构
^^^^^^^^

核心数据结构是 ``enclave_t`` ，表示单个飞地实例：

.. code-block:: c

   typedef struct penglai_enclave {
       unsigned int eid;           /* 由安全监控器分配的飞地ID */
       untrusted_mem_t* untrusted_mem;  /* 飞地可访问的非信任内存 */
       enclave_mem_t* enclave_mem;      /* 用于飞地代码/数据的安全内存 */
       vaddr_t kbuffer;                 /* 用于共享操作的内核缓冲区 */
       unsigned long kbuffer_size;
       unsigned long ocall_func_id;     /* OCALL状态 */
       unsigned long ocall_arg0;
       unsigned long ocall_arg1;
       unsigned long ocall_syscall_num;
       int is_running;                  /* 指示飞地执行状态的标志 */
   } enclave_t;

此结构维护了管理飞地整个生命周期所需的所有元数据。

用户参数结构
^^^^^^^^^^^^

驱动程序定义了多个结构，用于在用户应用程序和驱动程序之间传递参数：

.. code-block:: c

   struct penglai_enclave_user_param {
       unsigned long eid;
       unsigned long elf_ptr;
       long elf_size;
       long stack_size;
       unsigned long untrusted_mem_ptr;
       long untrusted_mem_size;
       long ocall_buf_size;
       int resume_type;
   };

此结构用于创建、运行、停止、恢复和销毁飞地。

IOCTL接口
---------

驱动程序通过一组IOCTL命令公开其功能，应用程序可以使用这些命令管理飞地：

.. list-table:: IOCTL命令
   :header-rows: 1
   :widths: 40 60

   * - IOCTL命令
     - 描述
   * - ``PENGLAI_ENCLAVE_IOC_CREATE_ENCLAVE``
     - 从ELF二进制文件创建新飞地
   * - ``PENGLAI_ENCLAVE_IOC_RUN_ENCLAVE``
     - 执行飞地
   * - ``PENGLAI_ENCLAVE_IOC_STOP_ENCLAVE``
     - 暂停飞地执行
   * - ``PENGLAI_ENCLAVE_IOC_RESUME_ENCLAVE``
     - 恢复暂停的飞地
   * - ``PENGLAI_ENCLAVE_IOC_DESTROY_ENCLAVE``
     - 终止并释放飞地资源
   * - ``PENGLAI_ENCLAVE_IOC_ATTEST_ENCLAVE``
     - 为飞地生成验证报告
   * - ``PENGLAI_ENCLAVE_MEMORY_RECLAIM``
     - 回收已销毁飞地的内存
   * - ``PENGLAI_ENCLAVE_IOC_DEBUG_PRINT``
     - 打印调试信息

主要的IOCTL处理函数将这些命令路由到各自的处理函数：

.. code-block:: c

   long penglai_enclave_ioctl(struct file* filep, unsigned int cmd, unsigned long args) {
       // 解析命令并分派到适当的处理程序
       switch(cmd) {
           case PENGLAI_ENCLAVE_IOC_CREATE_ENCLAVE:
               ret = penglai_enclave_create(filep, (unsigned long)ioctl_data);
               break;
           // 其他命令...
       }
       // ...
   }

飞地生命周期管理
----------------

创建飞地
^^^^^^^^

创建飞地涉及多个步骤：

1. 为飞地结构和安全页分配内存
2. 将ELF二进制文件加载到安全内存
3. 设置堆栈和其他内存区域
4. 与安全监控器通信以初始化飞地

.. mermaid::

   sequenceDiagram
       participant 用户应用程序
       participant 飞地驱动程序
       participant 安全监控器

       用户应用程序->>飞地驱动程序: IOCTL_CREATE_ENCLAVE
       飞地驱动程序->>飞地驱动程序: 分配飞地内存
       飞地驱动程序->>飞地驱动程序: 加载ELF二进制文件
       飞地驱动程序->>安全监控器: SBI_SM_CREATE_ENCLAVE
       安全监控器-->>飞地驱动程序: 飞地ID
       飞地驱动程序->>用户应用程序: 返回飞地ID

关键实现细节：

- 驱动程序根据ELF大小和堆栈大小计算所需内存
- 它通过分配内存页并跟踪它们来准备安全内存
- ELF二进制文件以适当的权限加载到安全内存
- 为飞地设置专用的堆栈区域

运行飞地
^^^^^^^^

当运行飞地时：

1. 驱动程序验证飞地ID
2. 它准备任何输入参数（非信任内存）
3. 它调用安全监控器切换到飞地模式
4. 驱动程序处理飞地退出（OCALLs，定时中断）

运行函数处理一个调度循环，处理飞地退出并恢复执行：

.. code-block:: c

   ret = SBI_CALL_1(SBI_SM_RUN_ENCLAVE, enclave_eid);
    
   while((ret.value == ENCLAVE_TIMER_IRQ) || (ret.value == ENCLAVE_OCALL)) {
       if (ret.value == ENCLAVE_TIMER_IRQ) {
           schedule();
           ret = SBI_CALL_3(SBI_SM_RESUME_ENCLAVE, enclave->eid, 
                            RESUME_FROM_TIMER_IRQ, get_cycles64() + DEFAULT_CLOCK_DELAY);
       } else {
           // 处理OCALLs
           ocall_func_id = enclave->ocall_func_id;
           switch(ocall_func_id) {
               case OCALL_SYS_WRITE:
                   // 处理写OCALL
                   break;
               // 其他OCALL类型
           }
       }
   }

参考：`penglai-enclave-ioctl.c <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/penglai-enclave-driver/penglai-enclave-ioctl.c>`_

OCALL机制
^^^^^^^^^

飞地可以执行外部调用（OCALLs）以请求来自非信任环境的服务。驱动程序支持多种OCALL类型：

1. **系统调用** ：允许飞地调用特定的系统功能
2. **用户定义的OCALLs** ：飞地与宿主应用程序之间的自定义交互
3. **内存管理OCALLs** ：用于扩展或释放内存

当飞地发出OCALL时，驱动程序：

1. 捕获OCALL类型和参数
2. 处理请求或返回到用户空间
3. 当准备好时恢复飞地并返回结果

对于用户定义的OCALLs，驱动程序返回到用户应用程序并带有特殊返回代码（ ``RETURN_USER_FOR_OCALL`` ），允许应用程序处理OCALL，然后通过恢复IOCTL恢复飞地。

内存管理
--------

内存模型
^^^^^^^^

蓬莱的内存模型包括几种类型的内存区域：

1. **安全内存** ：保护页，用于飞地代码和数据
2. **非信任内存** ：飞地与宿主共享的内存
3. **内核缓冲区** ：飞地与内核共享的内存

驱动程序负责：

- 为飞地分配安全内存
- 管理物理到虚拟地址的映射
- 在需要时扩展飞地内存
- 回收已销毁飞地的内存

内存扩展
^^^^^^^^

当飞地需要额外内存时，驱动程序提供机制以扩展其安全内存区域：

.. code-block:: c

   int handle_memory_extend(enclave_t * enclave) {
       unsigned long pages = enclave->ocall_arg0;
       unsigned long order = ilog2(pages - 1) + 1;
       unsigned long count = 0x1 << order;
       unsigned long addr;
       struct sbiret ret = {0};
    
       addr = __get_free_pages(GFP_HIGHUSER, order);
       if (!addr) {
           printk("KERNEL MODULE: can not get free pages which order is 0x%lx", order);
           return -1;
       }
       ret = SBI_CALL_2(SBI_SM_MEMORY_EXTEND, __pa(addr), count << RISCV_PGSHIFT);
    
       return ret.value;
   }

此函数在飞地发出OCALL请求额外内存时调用。

与安全监控器的通信
------------------

驱动程序通过RISC-V SBI调用与安全监控器通信。它定义了包装宏以简化这些调用：

.. code-block:: c

   #define SBI_CALL_1(func_id, arg1)        sbi_ecall(SBI_EXT_PENGLAI_HOST, func_id, arg1, 0, 0, 0, 0, 0)
   #define SBI_CALL_2(func_id, arg1, arg2)  sbi_ecall(SBI_EXT_PENGLAI_HOST, func_id, arg1, arg2, 0, 0, 0, 0)
   #define SBI_CALL_3(func_id, arg1, arg2, arg3) sbi_ecall(SBI_EXT_PENGLAI_HOST, func_id, arg1, arg2, arg3, 0, 0, 0)

关键SBI功能ID包括：

- ``SBI_SM_CREATE_ENCLAVE`` (99)：创建新飞地
- ``SBI_SM_RUN_ENCLAVE`` (97)：执行飞地
- ``SBI_SM_STOP_ENCLAVE`` (96)：停止飞地
- ``SBI_SM_DESTROY_ENCLAVE`` (94)：销毁飞地

参考：`penglai-enclave.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/penglai-enclave-driver/penglai-enclave.h>`_

验证
----

验证是飞地安全的关键特性，允许远程方验证飞地的身份和完整性。驱动程序支持通过 ``PENGLAI_ENCLAVE_IOC_ATTEST_ENCLAVE`` IOCTL生成验证报告。

验证过程：

1. 用户应用程序使用随机数请求验证
2. 驱动程序调用安全监控器生成验证报告
3. 报告包括飞地的测量值和签名
4. 报告返回给应用程序

.. code-block:: c

   int penglai_enclave_attest(struct file * filep, unsigned long args) {
       struct penglai_enclave_ioctl_attest_enclave * enclave_param = 
           (struct penglai_enclave_ioctl_attest_enclave*) args;
       struct report_t *report = kmalloc(sizeof(struct report_t), GFP_KERNEL);
       // ...
       
       ret = SBI_CALL_3(SBI_SM_ATTEST_ENCLAVE, enclave->eid, __pa(report), 
                       enclave_param->nonce);
       enclave_param->report = *report;
       // ...
   }

验证报告包含：

- 飞地初始状态的哈希值
- 来自安全监控器的签名
- 公钥信息
- 请求的随机数（防止重放攻击）

错误处理
--------

驱动程序在多个级别实现错误处理：

1. **输入验证** ：在操作前检查参数
2. **资源可用性** ：验证内存分配成功
3. **SBI调用结果** ：处理来自安全监控器的错误代码
4. **用户空间交互** ：验证用户空间内存访问

错误代码通过IOCTL返回值传播回用户应用程序。常见错误包括：

- ``ENCLAVE_NO_MEMORY`` (-2)：没有足够的安全内存
- ``ENCLAVE_UNKNOWN_ERROR`` (-1)：通用失败
- ``-EINVAL`` ：无效参数
- ``-EFAULT`` ：内存访问错误

并发控制
--------

驱动程序使用全局自旋锁（ ``enclave_big_lock`` ）保护飞地操作的关键部分：

.. code-block:: c

   DEFINE_SPINLOCK(enclave_big_lock);
    
   void acquire_big_lock(const char * str) {
       spin_lock(&enclave_big_lock);
       dprint("[PENGLAI Driver@%s] %s get lock\n", __func__, str);
   }
    
   void release_big_lock(const char * str) {
       spin_unlock(&enclave_big_lock);
       dprint("[PENGLAI Driver@%s] %s release lock\n", __func__, str);
   }

这确保了飞地创建和内存分配等操作被正确同步。

总结
----

蓬莱飞地驱动程序为用户应用程序和安全飞地环境之间提供了全面的接口。通过其IOCTL接口，它使应用程序能够：

1. 创建和管理安全飞地
2. 加载和执行受信任的代码
3. 促进受信任和非受信任世界之间的通信
4. 管理安全内存资源
5. 通过验证验证飞地身份

理解驱动程序的架构和接口对于希望在应用程序中利用蓬莱可信执行环境的开发者至关重要。

构建和加载
----------

构建飞地驱动：

.. code-block:: bash

   cd penglai-enclave-driver
   make
   
加载驱动：

.. code-block:: bash

   insmod penglai.ko

故障排除
--------

常见问题和解决方案：

1. **编译错误** ：确保内核头文件已安装
2. **加载失败** ：检查内核版本兼容性
3. **权限错误** ：确保以root权限运行

参考资料
--------

- 源代码：penglai-enclave-driver目录
- 相关文档：OpenSBI集成、sPMP实现

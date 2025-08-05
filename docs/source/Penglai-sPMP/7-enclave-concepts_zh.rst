飞地技术概念
============

飞地技术代表了计算安全范式的根本转变，从基于边界的保护转向基于环境的隔离。其核心是 **飞地** ，这是一块受保护的内存区域，能够保证代码和数据的机密性和完整性，即使在存在特权恶意软件的情况下也是如此。Penglai项目专门为RISC-V架构实现了这一安全概念，利用其可扩展的指令集和物理内存保护特性。

与传统的专注于检测和阻止威胁的安全方法不同，飞地创造了"安全岛"，使得敏感计算可以在与系统其他部分（包括操作系统本身）隔离的环境中进行。这对于处理敏感数据的应用程序（如加密密钥、个人信息或专有算法）尤为重要。

Penglai中的核心飞地概念
-----------------------

飞地隔离
^^^^^^^^

飞地安全的基础是与其他系统的 **强隔离** 。Penglai通过以下几种机制实现这一点：

1. **内存隔离** ：使用RISC-V的物理内存保护（PMP）特性，并增强监督扩展（sPMP）
2. **执行隔离** ：确保飞地代码以适当的权限运行
3. **状态保护** ：在中断或上下文切换期间保留和保护飞地状态

这种隔离确保操作系统或其他应用程序无法直接访问飞地的内存或干扰其执行。

飞地抽象
^^^^^^^^

在Penglai中，飞地由以下C结构表示：

.. code-block:: c

   typedef struct penglai_enclave {
       unsigned int eid;               /* 唯一的飞地标识符 */
       untrusted_mem_t* untrusted_mem; /* 主机可访问的内存 */
       enclave_mem_t* enclave_mem;     /* 受保护的安全内存 */
       vaddr_t kbuffer;                /* 飞地的内核缓冲区 */
       unsigned long kbuffer_size;     /* 内核缓冲区的大小 */
       unsigned long ocall_func_id;    /* 用于外部调用的标识符 */
       unsigned long ocall_arg0;       /* OCALL参数 */
       unsigned long ocall_arg1;
       unsigned long ocall_syscall_num;
       int is_running;                 /* 执行状态标志 */
   } enclave_t;

该结构定义了飞地的基本属性，包括其身份、内存区域（包括安全和非安全）、通信缓冲区和执行状态。

飞地中的内存管理
----------------

安全与非信任内存
^^^^^^^^^^^^^^^^

Penglai区分两种类型的内存：

1. **飞地内存（安全）** ：只有飞地代码在运行时才能访问的受保护内存。该内存存储机密代码和数据。
2. **非信任内存** ：飞地和主机系统都可以访问的内存，主要用于飞地与外部世界的通信。

.. code-block:: c

   struct enclave_mem {
       pt_entry_t* enclave_root_pt;
       struct list_head free_mem;
       unsigned long size;
       vaddr_t vaddr;
       paddr_t paddr;
   };
    
   struct untrusted_mem {
       vaddr_t addr;
       long size;
   };

这种分离确保敏感数据不会泄露到飞地受保护环境之外。

安全内存分配
^^^^^^^^^^^^

当创建飞地时，通过特殊的SBI（监督二进制接口）调用向安全监视器分配安全内存：

.. mermaid::

   sequenceDiagram
       participant 应用程序
       participant 飞地驱动
       participant 安全监视器
       participant 内存管理器

       应用程序->>飞地驱动: 请求创建飞地
       飞地驱动->>安全监视器: SBI_SM_ALLOC_ENCLAVE_MEM
       安全监视器->>内存管理器: 分配安全内存
       内存管理器-->>安全监视器: 返回安全内存
       安全监视器-->>飞地驱动: 返回安全内存信息
       飞地驱动->>飞地驱动: 设置页表
       飞地驱动-->>应用程序: 返回飞地句柄

如果安全内存不足，系统将分配常规内存，然后使用 ``SBI_SM_MEMORY_EXTEND`` 调用将其扩展为安全内存。

页管理
^^^^^^

飞地使用类似于标准RISC-V内存管理的多级页表结构。关键功能包括：

- ``enclave_alloc_page`` ：从飞地的空闲内存池中分配一页，并将其映射到虚拟地址
- ``map_va2pa`` ：将虚拟地址映射到具有保护标志的特定物理地址
- ``walk_enclave_pt`` ：遍历页表以查找特定条目，必要时创建中间条目

这些页管理功能确保了正确的内存映射，同时保持隔离。

参考：`penglai-enclave-page.c <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/penglai-enclave-driver/penglai-enclave-page.c>`_

飞地生命周期
------------

创建
^^^^

飞地创建涉及多个步骤：

1. 为飞地分配内核结构
2. 向安全监视器请求安全内存
3. 初始化内存管理结构
4. 分配唯一标识符

.. code-block:: c

   enclave_t* create_enclave(int total_pages) {
       // 分配内核结构
       // 通过SBI调用请求安全内存
       // 初始化内存管理
       // 返回飞地句柄
   }

此过程建立了安全环境，可信代码可以在其中执行。

执行
^^^^

飞地通过特定的SBI调用（ ``SBI_SM_RUN_ENCLAVE`` ）执行，该调用触发从正常世界执行切换到安全世界。执行涉及：

1. 保存主机上下文
2. 配置PMP/sPMP寄存器以强制内存隔离
3. 跳转到飞地入口点
4. 完成后恢复主机上下文

飞地可以通过OCALLs临时退出执行，或在其任务完成时永久退出。

销毁
^^^^

当飞地不再需要时，其资源将被回收：

.. code-block:: c

   int destroy_enclave(enclave_t* enclave) {
       enclave_mem_t* enclave_mem = enclave->enclave_mem;
       untrusted_mem_t* untrusted_mem = enclave->untrusted_mem;
       enclave_mem_destroy(enclave_mem);
       // 释放内核结构
       return 0;
   }

这包括释放安全内存、移除页表和释放内核结构。

RISC-V硬件保护机制
------------------

物理内存保护（PMP）
^^^^^^^^^^^^^^^^^^^

RISC-V PMP是一种硬件特性，允许为物理内存的特定区域指定访问权限。基本的PMP机制允许M模式（机器模式）软件为S模式（监督模式）和U模式（用户模式）设置访问权限。

监督PMP（sPMP）扩展
^^^^^^^^^^^^^^^^^^^

Penglai-Enclave-sPMP项目实现了一个名为监督PMP（sPMP）的扩展，增强了标准PMP的功能：

1. 允许S模式（通常是OS内核）配置一部分PMP条目
2. 保持M模式的监督和控制
3. 允许OS动态分配和保护安全区域

这一扩展对于TEE实现特别有价值，因为它允许更灵活地管理安全区域，同时保持强大的安全保证。

与飞地的通信
------------

外部调用（OCALLs）
^^^^^^^^^^^^^^^^^^

飞地在隔离环境中运行，但通常需要与外部世界交互。OCALLs为飞地提供了一种机制，用于请求主机系统的服务。Penglai定义了多种OCALL类型：

.. code-block:: c

   /* OCALL代码 */
   #define OCALL_TIMER_IRQ                   2000
   #define OCALL_MEMORY_EXTEND            2001
   #define OCALL_MEMORY_FREE              2002
   #define OCALL_SYSCALL                  2003

OCALL机制的工作方式如下：

1. 飞地设置OCALL函数ID和参数
2. 执行受控退出到主机
3. 主机处理请求并将控制权返回给飞地

这种受控接口确保飞地可以访问外部服务，但这样做不会损害其安全性。

安全模型
--------

Penglai飞地的安全模型建立在几个原则之上：

1. **硬件信任根** ：使用RISC-V PMP/sPMP作为隔离的硬件基础
2. **最小可信计算基（TCB）** ：保持安全监视器小巧简单
3. **安全内存管理** ：严格隔离安全内存和普通内存
4. **安全入口/退出** ：受控的普通世界和安全世界之间的转换

该模型即使在操作系统被攻破的情况下也提供了强大的安全保证，因为硬件保护机制无法被运行在OS权限级别的软件绕过。

与OpenSBI的集成
---------------

Penglai设计用于与OpenSBI集成，OpenSBI是RISC-V的开源监督二进制接口实现。OpenSBI提供了M模式环境，其中大部分安全执行发生。

集成涉及：

1. 扩展OpenSBI以包含Penglai特定功能
2. 实现用于飞地操作的SBI调用
3. 在启动期间设置PMP/sPMP配置
4. 管理安全世界转换

这种与固件的紧密集成确保在OS内核获得控制权之前，安全保护在启动过程的早期就已建立。

实际应用和用例
--------------

像Penglai提供的飞地支持多种安全关键应用：

1. **安全密钥管理** ：保护加密密钥不被泄露，即使OS被攻破
2. **机密计算** ：处理敏感数据的同时保持隐私
3. **安全认证** ：在隔离环境中执行认证操作
4. **安全关键代码的可信执行** ：在防篡改环境中运行安全检查或验证

对于RISC-V来说，Penglai在开放架构上提供了这些能力，相比于专有TEE解决方案，具有更高的透明度和可定制性。

结论
----

Penglai的飞地技术代表了RISC-V系统安全的重要进步。通过利用基于硬件的PMP/sPMP隔离，它提供了强大的安全保证，同时通过其sPMP扩展保持了灵活性。清晰的安全和非安全内存分离、受控的通信接口以及与OpenSBI的集成，创建了一个适用于广泛安全敏感应用的全面可信执行环境。

随着RISC-V在各个领域的不断普及，从嵌入式系统到数据中心，像Penglai提供的那样强大的安全机制将变得更加重要，使其成为构建下一代安全系统的宝贵技术。

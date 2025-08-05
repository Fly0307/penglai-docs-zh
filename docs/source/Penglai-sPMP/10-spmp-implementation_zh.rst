sPMP实现
========

管理物理内存保护（sPMP）是标准 RISC-V 物理内存保护（PMP）机制的一个扩展，它在管理级别上提供硬件强制的内存隔离。虽然标准的 PMP 在机器模式级别上运行，sPMP 将类似的功能带到了管理模式，为 Penglai 系统中的隔离区实现了细粒度的内存访问控制。

sPMP 在 Penglai 隔离区系统中充当关键的安全原语，通过以下方式：

- 强制不同隔离区之间的内存隔离
- 保护隔离区内存免受操作系统未经授权的访问
- 在必要时允许受控的内存共享

这种实现对于 TEE（可信执行环境）系统尤为重要，在这些系统中，强大的隔离保证是安全模型的基础。

.. note::
   当前sPMP的硬件规范和特性并未支持，下述sPMP相关的保护机制在penglai Enclave中也尚未启用，主要由PMP实现隔离区保护。但sPMP隔离机制和PMP隔离相似。

sPMP 架构
---------

sPMP 寄存器
^^^^^^^^^^^

sPMP 通过一组控制和状态寄存器（CSRs）实现，这些寄存器定义了受保护的内存区域：

- ``spmpaddr0`` 至 ``spmpaddr7`` （0x1b0-0x1b7）：地址寄存器，定义内存区域边界
- ``spmpcfg0`` （0x1a0）：配置寄存器，包含每个区域的权限位
- ``spmpexpt`` （0x145）：当发生 sPMP 违规时设置的异常寄存器

Penglai 中的实现支持 **8 个 sPMP 区域** （由 ``NSPMP`` 定义为 8），在灵活性和实现复杂性之间提供了合理的平衡。

权限配置
^^^^^^^^

每个 sPMP 区域在 ``spmpcfg0`` 中有相关的权限位定义：

.. list-table:: sPMP权限配置
   :header-rows: 1
   :widths: 15 20 65

   * - 权限
     - 十六进制值
     - 描述
   * - R
     - 0x01
     - 读权限
   * - W
     - 0x02
     - 写权限
   * - X
     - 0x04
     - 执行权限
   * - A
     - 0x18
     - 地址模式（2 位）
   * - L
     - 0x80
     - 锁定位

``spmpcfg0`` 寄存器分为 8 位字段，每个字段对应一个 sPMP 区域：

.. code-block:: none

   |63    56|55    48|47    40|39    32|31    24|23    16|15     8|7      0|
   |spmp7cfg|spmp6cfg|spmp5cfg|spmp4cfg|spmp3cfg|spmp2cfg|spmp1cfg|spmp0cfg|

地址模式
^^^^^^^^

sPMP 支持多种地址模式，决定内存区域的定义方式：

.. list-table:: sPMP地址模式
   :header-rows: 1
   :widths: 15 20 65

   * - 模式
     - 十六进制值
     - 描述
   * - TOR
     - 0x08
     - 范围顶部：区域从上一个 sPMP 地址延伸到当前地址
   * - NA4
     - 0x10
     - 4 字节自然对齐区域
   * - NAPOT
     - 0x18
     - 自然对齐的幂次方区域
   * - OFF
     - 0x00
     - 区域被禁用

sPMP 配置 API
-------------

Penglai 提供了一个简单的 API 用于配置 sPMP 区域：

.. code-block:: c

   struct spmp_config_t {
     uintptr_t paddr;    // 区域的物理地址
     unsigned long size; // 区域大小
     uintptr_t perm;     // 权限（R/W/X）
     uintptr_t mode;     // 地址模式
   };
    
   // 设置特定的 sPMP 区域
   void set_spmp(int spmp_idx, struct spmp_config_t config);
    
   // 清除 sPMP 区域
   void clear_spmp(int spmp_idx);
    
   // 获取 sPMP 区域的配置
   struct spmp_config_t get_spmp(int spmp_idx);

实现包括用于读取和设置 sPMP CSRs 的辅助宏：

.. code-block:: c

   // 设置 sPMP 配置
   #define SPMP_SET(n, g, addr, pmpc)  _SPMP_SET(n, g, addr, pmpc)
    
   // 读取 sPMP 配置
   #define SPMP_READ(n, g, addr, pmpc) _SPMP_READ(n, g, addr, pmpc)

这些宏处理访问 sPMP CSRs 的底层细节，包括通过 sfence.vma 指令进行适当的同步。

参考：`spmp.h#L52-L84 <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.3/include/sm/platform/spmp/spmp.h#L52-L84>`_

使用 sPMP 进行内存管理
----------------------

内存区域管理
^^^^^^^^^^^^

Penglai 实现了一个与 sPMP 协作的内存管理系统，用于为隔离区分配和保护内存。该系统定义了几个关键数据结构：

.. mermaid::

   classDiagram
       class mm_region_t {
           int valid
           uintptr_t paddr
           unsigned long size
           mm_list_head_t* mm_list_head
       }

       class mm_list_head_t {
           int order
           mm_list_head_t* prev_list_head
           mm_list_head_t* next_list_head
           mm_list_t* mm_list
       }

       class mm_list_t {
           int order
           mm_list_t* prev_mm
           mm_list_t* next_mm
       }

       mm_region_t --> mm_list_head_t
       mm_list_head_t --> mm_list_t

这些结构实现了一个 **伙伴内存分配系统** ，其中：

- 内存以 2 的幂次方大小的块进行管理
- 相同大小的空闲块通过链表进行跟踪
- 当一个块被分割时，生成的"伙伴"被添加到适当大小的列表中

参考：`enclave_mm.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.3/include/sm/platform/pmp/enclave_mm.h>`_

隔离区内存保护
^^^^^^^^^^^^^^

内存管理系统提供函数以授予和撤销对内存区域的访问：

.. code-block:: c

   // 授予内核对内存区域的访问权限
   int grant_kernel_access(void* paddr, unsigned long size);
    
   // 授予隔离区对其内存区域的访问权限
   int grant_enclave_access(struct enclave_t* enclave);
    
   // 撤销内核对内存区域的访问权限
   int retrieve_kernel_access(void* paddr, unsigned long size);
    
   // 在隔离区被销毁时撤销其访问权限
   int retrieve_enclave_access(struct enclave_t *enclave);

这些函数配置 sPMP 条目，以对不同内存区域实施适当的访问权限。

参考：`enclave_mm.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.3/include/sm/platform/pmp/enclave_mm.h>`_

内存分配 API
^^^^^^^^^^^^

内存管理系统暴露了以下 API：

.. code-block:: c

   // 使用内存区域初始化内存管理系统
   uintptr_t mm_init(uintptr_t paddr, unsigned long size);
    
   // 分配请求大小的内存（可能返回多于请求的内存）
   void* mm_alloc(unsigned long req_size, unsigned long* resp_size);
    
   // 释放先前分配的内存
   int mm_free(void* paddr, unsigned long size);

这些函数处理底层的伙伴分配系统，并与 sPMP 配置协同工作，确保内存得到适当保护。

与 OpenSBI 和 Linux 内核的集成
------------------------------

OpenSBI 集成
^^^^^^^^^^^^

Penglai 将 sPMP 集成到 OpenSBI 框架中，该框架实现安全监控功能。在 M 模式下运行时，OpenSBI 处理：

1. 隔离区内存保护的 sPMP 配置
2. 不同隔离区之间的切换（根据需要重新配置 sPMP）
3. 捕获和处理 sPMP 违规

在 ``penglai-enclave.h`` 中定义的 SBI 调用（SBI_SM_* 常量）提供了 Linux 内核驱动程序和 OpenSBI 实现之间的接口。

Linux 内核驱动
^^^^^^^^^^^^^^

Linux 内核中的 Penglai 隔离区驱动程序通过 SBI 调用与 sPMP 功能接口：

.. code-block:: c

   // 示例：为隔离区分配安全内存
   ret = SBI_CALL_1(SBI_SM_ALLOC_ENCLAVE_MEM, __pa(require_sec_memory));
   pa = require_sec_memory->paddr;
    
   // 示例：扩展可用于安全监控的内存
   ret = SBI_CALL_2(SBI_SM_MEMORY_EXTEND, __pa(addr), (1 << (order+RISCV_PGSHIFT)));

驱动程序不直接操作 sPMP 寄存器，这些寄存器只能从 M 模式访问。相反，它通过 SBI 接口请求操作。

安全模型
--------

内存隔离保证
^^^^^^^^^^^^

sPMP 实现提供了几个关键的安全保证：

1. **隔离区之间的隔离** ：一个隔离区无法访问另一个隔离区的内存
2. **操作系统与隔离区之间的隔离** ：运行在 S 模式下的操作系统无法访问隔离区内存
3. **受控共享** ：内存可以在明确配置时选择性地共享

这些保证由硬件通过 sPMP 机制强制执行，提供了对软件错误和恶意攻击的强大保护。

异常处理
^^^^^^^^

当发生未经授权的访问尝试时，sPMP 触发异常并设置 ``spmpexpt`` 寄存器（0x145）。安全监控器可以：

1. 通过 ``spmpexpt`` 寄存器检测违规
2. 确定违规访问
3. 采取适当行动（终止隔离区、记录违规等）

参考：`spmp.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.3/include/sm/platform/spmp/spmp.h>`_

使用流程
--------

Penglai 系统中 sPMP 的典型使用流程如下（同PMP流程）：

.. mermaid::

   sequenceDiagram
       participant 应用程序
       participant Linux内核
       participant OpenSBI(M模式)
       participant sPMP硬件

       应用程序->>Linux内核: 创建隔离区请求
       Linux内核->>OpenSBI(M模式): SBI_SM_ALLOC_ENCLAVE_MEM
       OpenSBI(M模式)->>OpenSBI(M模式): mm_alloc()
       OpenSBI(M模式) ->>sPMP硬件: 配置sPMP区域
       OpenSBI(M模式)->>Linux内核: 返回分配的内存

       应用程序->>Linux内核: 运行隔离区
       Linux内核->>OpenSBI(M模式): SBI_SM_RUN_ENCLAVE
       OpenSBI(M模式)->>sPMP硬件: 为隔离区更新sPMP
       OpenSBI(M模式)->> 应用程序: 切换到隔离区代码
       Note over 应用程序: 隔离区执行

       应用程序->>OpenSBI(M模式): 退出/OCALL
       OpenSBI(M模式)->>sPMP硬件: 为内核恢复sPMP
       OpenSBI(M模式)->>Linux内核: 返回到内核

       应用程序->>Linux内核: 销毁隔离区
       Linux内核->>OpenSBI(M模式): SBI_SM_DESTROY_ENCLAVE
       OpenSBI(M模式)->>sPMP硬件: 清除sPMP区域
       OpenSBI(M模式)->>OpenSBI(M模式): mm_free()
       OpenSBI(M模式)->>Linux内核: 确认销毁

性能考虑
--------

优化策略
^^^^^^^^

1. **最小化 sPMP 区域数量** ：仅有 8 个 sPMP 区域可用，仔细的内存布局可以减少所需区域数量

2. **连续内存分配** ：伙伴分配系统尝试提供连续内存，以减少碎片

3. **有限的重配置** ：sPMP 区域仅在以下情况下重新配置：

   - 创建或销毁隔离区
   - 在隔离区之间切换
   - 动态内存操作（扩展/释放）

4. **区域重叠检查** ：系统使用辅助宏高效检查区域重叠：

   .. code-block:: c

      // 检查区域是否重叠
      #define region_overlap(pa0, size0, pa1, size1) (((pa0<=pa1) && ((pa0+size0)>pa1)) \
          || ((pa1<=pa0) && ((pa1+size1)>pa0)))
       
      // 检查一个区域是否包含另一个区域
      #define region_contain(pa0, size0, pa1, size1) (((unsigned long)(pa0) <= (unsigned long)(pa1)) \
          && (((unsigned long)(pa0) + (unsigned long)(size0)) >= ((unsigned long)(pa1) + (unsigned long)(size1))))

参考：`enclave_mm.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.3/include/sm/platform/pmp/enclave_mm.h>`_

结论
----

Penglai 中的 sPMP 实现为隔离区系统提供了坚实的基础，通过将 RISC-V 的 PMP 机制扩展到管理级别，它实现了硬件强制的安全边界，隔离了隔离区和操作系统。与 OpenSBI 和 Linux 内核驱动的仔细集成，创建了一个完整的系统，开发者可以利用它构建具有强大隔离保证的安全应用程序。

理解 sPMP 实现对于在 Penglai 隔离区上工作的开发者至关重要，因为它支撑着安全模型，并影响着如何分配和管理内存以实现最佳的安全性和性能。

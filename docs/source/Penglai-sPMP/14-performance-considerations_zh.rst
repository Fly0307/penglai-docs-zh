性能考量
===========

本文档概述了Penglai Enclave sPMP的关键性能考量，帮助开发者优化其安全应用，同时理解其背后的权衡。

性能概述
--------

Penglai Enclave旨在在RISC-V平台上平衡 **安全性** 和 **性能**。如引言中所述，Penglai的目标是"安全、高性能且可扩展"。了解性能特性将有助于您设计高效的可信应用。

内存管理影响
------------

Enclave内存分配
~~~~~~~~~~~~~~~

内存管理是Penglai中一个重要的性能因素。系统从安全区域分配enclave内存，谨慎平衡安全性和效率：

- **Enclave创建**：在enclave创建期间，内存从安全监视器管理的安全池中分配。此分配过程包括多个SBI调用，可能会影响启动时间。
- **页面级粒度**：内存以页面粒度（4KB）管理，空闲内存以链表结构跟踪。这提供了灵活性，但与较大块分配相比有一定的开销。

参考：`penglai-enclave.c <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/penglai-enclave-driver/penglai-enclave.c>`_，`penglai-enclave-page.c <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/penglai-enclave-driver/penglai-enclave-page.c>`_

页表管理
~~~~~~~~

页表管理对性能有显著影响：

- **多级页表**：系统使用多级页表，每级查找都会增加内存操作的延迟。
- **页表遍历**：函数 ``walk_enclave_pt()`` 执行页表遍历，这是必要的，但会增加内存操作的开销。
- **TLB刷新**：修改页表的操作通常需要TLB刷新（sfence.vma），进一步增加延迟。

参考：`penglai-enclave-page.c <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/penglai-enclave-driver/penglai-enclave-page.c>`_

Enclave生命周期性能
--------------------

创建与销毁
~~~~~~~~~~

enclave的创建和销毁涉及影响性能的重要操作：

- **创建开销**：创建enclave需要内存分配、PMP配置和各种结构的初始化。这些操作相对昂贵，应在性能关键应用中尽量减少。
- **动态内存分配**：系统使用kmalloc在enclave操作期间进行各种分配，可能会引入不可预测的延迟。

参考：`penglai-enclave.c <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/penglai-enclave-driver/penglai-enclave.c>`_，`enclave.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.2/include/sm/enclave.h>`_

上下文切换
~~~~~~~~~~

正常世界和enclave世界之间的上下文切换引入性能开销：

- **世界转换**：每次从正常世界到enclave世界的转换都涉及保存和恢复CPU上下文以及更新PMP配置。
- **时间分片**：enclave按时间分片（由ENCLAVE_TIME_CREDITS定义）操作，这影响调度和响应性。

参考：`enclave.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.2/include/sm/enclave.h>`_

PMP配置影响
-----------

物理内存保护（PMP）是Penglai安全模型的基础，但对性能有影响：

- **PMP寄存器更新**：更新PMP寄存器需要同步和TLB刷新，在上下文切换期间增加延迟。
- **有限的PMP条目**：RISC-V平台通常有有限的PMP寄存器数量（定义为NPMP，即16个），这限制了内存区域的高效保护方式。
- **PMP配置开销**：如 ``set_pmp_and_sync()`` 等函数配置PMP条目并在核心间同步，增加了enclave操作的开销。

参考：`pmp.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.2/include/sm/pmp.h>`_

优化OCalls和ECalls
------------------

enclave与不可信世界之间的调用对性能有显著影响：

.. mermaid::

   sequenceDiagram
       participant 不可信世界
       participant 内核驱动
       participant 安全监视器
       participant Enclave世界

       不可信世界->>内核驱动: ECall请求
       内核驱动->>安全监视器: SBI_SM_ENCLAVE_RUN
       安全监视器->>Enclave世界: 上下文切换
       Note right of Enclave世界: Enclave执行
       Enclave世界->>安全监视器: OCall请求
       安全监视器->>内核驱动: 恢复主机
       内核驱动->>不可信世界: 处理OCall
       不可信世界->>内核驱动: OCall响应
       内核驱动->>安全监视器: SBI_SM_ENCLAVE_RESUME
       安全监视器->>Enclave世界: 恢复Enclave

- **最小化世界转换**：每次enclave与正常世界之间的转换（ECalls和OCalls）都会产生开销。尽可能批量操作以减少转换。
- **缓冲区管理**：enclave与不可信世界之间的共享缓冲区需要谨慎管理，可能涉及额外的复制操作。

参考：`enclave.h <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/opensbi-1.2/include/sm/enclave.h>`_

中断处理与性能
--------------

中断处理影响enclave的响应性：

- **定时器中断**：系统处理定时器中断以强制执行时间分片和enclave的抢占。
- **中断延迟**：当enclave执行期间发生中断时，涉及世界切换开销以处理中断。

性能调优建议
------------

内存优化
~~~~~~~~

- **适当大小的Enclave**：仅分配enclave实际需要的内存。较大的enclave会增加内存压力和PMP配置复杂性。
- **最小化页表操作**：将相关数据分组以最小化页表遍历和TLB未命中。
- **高效的内存布局**：组织enclave内存以改善局部性并减少缓存未命中。

减少世界转换
~~~~~~~~~~~~

- **批量操作**：将多个操作合并为单个ECall或OCall，以减少世界转换次数。
- **谨慎的接口设计**：设计enclave接口以最小化在安全和不安全世界之间频繁转换的需求。
- **缓冲区管理**：使用高效的缓冲区传递技术以减少世界间的复制操作。

硬件考量
~~~~~~~~

- **PMP寄存器**：在设计包含多个enclave的复杂系统时，注意有限的PMP寄存器数量（16个）。
- **CPU选择**：对于生产部署，选择具有加速TEE操作的硬件特性的RISC-V处理器，如快速PMP切换。

与其他TEE的性能比较
--------------------

Penglai Enclave sPMP与其他RISC-V TEE解决方案相比，提供有竞争力的性能：

.. list-table:: 性能比较
   :header-rows: 1
   :widths: 20 20 30 30

   * - 特性
     - Penglai sPMP
     - 传统PMP-based TEEs
     - TrustZone-like TEEs
   * - 内存隔离
     - 硬件（PMP）
     - 硬件（PMP）
     - 硬件（地址过滤）
   * - 世界切换开销
     - 中等
     - 高
     - 低-中等
   * - 内存灵活性
     - 高
     - 低-中等
     - 中等
   * - 多enclave支持
     - 是
     - 有限
     - 有限

高级性能考量
------------

多enclave场景
~~~~~~~~~~~~~

当同时运行多个enclave时：

- **PMP寄存器压力**：由于PMP寄存器有限，支持多个并发enclave可能需要更复杂的内存管理和上下文切换。
- **调度影响**：时间分片方法影响多个enclave如何共享CPU资源。

与openEuler的集成
~~~~~~~~~~~~~~~~~~

当与openEuler集成时（如仓库中所示）：

- **驱动加载**：加载Penglai驱动的方法影响启动时间和系统集成。
- **内核交互**：与openEuler内核的高效交互影响整体系统性能。

参考：`run_openeuler.sh <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/opensbi/run_openeuler.sh>`_

结论
----

了解Penglai Enclave sPMP的性能特性有助于开发者构建高效的安全应用。该系统提供了安全性和性能的良好平衡，但需要谨慎设计以针对特定用例进行优化。在设计enclave应用时，考虑内存管理、上下文切换和PMP配置的影响。

对于需要更高性能的应用，可以考虑探索README中提到的Penglai-TVM版本，该版本提供了一些高级特性，可能为特定用例提供更好的性能。

.. seealso::
   
   - :doc:`10-spmp-implementation_zh` - sPMP技术实现详情
   - :doc:`12-security-model_zh` - 安全模型设计
   - :doc:`6-architecture-overview_zh` - 系统架构概览

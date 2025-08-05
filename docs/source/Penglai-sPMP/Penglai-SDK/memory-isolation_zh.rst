内存隔离
===========

内存隔离是蓬莱飞地（Penglai Enclave）的基础安全机制之一。本文档解释了蓬莱如何实现强大的内存隔离，以保护飞地应用免受来自不信任组件（包括操作系统）的潜在攻击。

内存隔离确保飞地的私有内存不能被飞地外的任何实体访问，包括特权软件如操作系统。这种保护对于维护飞地内敏感数据和代码的机密性和完整性至关重要。

RISC-V架构中的内存隔离
-------------------------

蓬莱利用RISC-V架构的内存保护机制来实现隔离。系统使用在 ``riscv64.h`` 中定义的基于页的保护模型：

.. code-block:: c

    /* 页表项（PTE）字段 */
    #define PTE_V     0x001 // 有效
    #define PTE_R     0x002 // 读
    #define PTE_W     0x004 // 写
    #define PTE_X     0x008 // 执行
    #define PTE_U     0x010 // 用户
    #define PTE_G     0x020 // 全局
    #define PTE_A     0x040 // 已访问
    #define PTE_D     0x080 // 已修改

这些权限位控制对内存页的访问，并由硬件强制执行，为内存隔离提供了坚实的基础。

参考：`riscv64.h#L27-L36 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/riscv64.h#L27-L36>`_

蓬莱飞地的内存布局
-------------------

蓬莱飞地具有明确定义的内存布局，将信任和非信任内存区域分开：

.. code-block::

    /***********************/  /*0x1000000000 + 2*4096*/
    /*    非信任内存    */
    /***********************/  /*0x1000000000*/
    /*                     */
    /***********************/  /*brk + 16*4096*/
    /*        堆         */
    /***********************/  /*brk*/
    /*      代码与数据    */
    /***********************/  /*0x1000*/

- **代码与数据段**：从地址0x1000开始，包含飞地的可执行代码和静态数据
- **堆段**：位于代码与数据段之上，用于动态内存分配
- **非信任内存**：位于更高地址，用于与宿主通信

这种布局确保了信任飞地内存和非信任外部内存之间的适当分离。

参考：`eapp.h#L4-L15 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/eapp.h#L4-L15>`_

内存隔离实现
-------------

飞地内存结构
^^^^^^^^^^^^^

蓬莱使用 ``enclave_mem`` 结构定义飞地内存：

.. code-block:: c

    struct enclave_mem
    {
        pt_entry_t* enclave_root_pt;  // 飞地的根页表
        free_mem_t* free_mem;         // 用于分配的空闲内存列表
        unsigned long size;           // 飞地内存大小
        vaddr_t vaddr;                // 虚拟地址基地
        paddr_t paddr;                // 物理地址基地
    };

此结构管理飞地的所有内存相关操作，包括页表和内存分配。

参考：`penglai-enclave-page.h#L47-L54 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/penglai-enclave-page.h#L47-L54>`_

页表管理
^^^^^^^^^

蓬莱实现了一个三级页表（由 ``RISCV_PT_LEVEL 3`` 定义）来将虚拟地址转换为物理地址。页表遍历器在映射或访问内存时遍历此结构：

.. code-block:: c

    static pt_entry_t * walk_enclave_pt(free_mem_t* free_mem, pt_entry_t* enclave_root_pt, vaddr_t vaddr, bool create)
    {
        pt_entry_t* pgdir = enclave_root_pt;
        int i;
     
        for(i = 0; i < RISCV_PT_LEVEL-1; i++)
        {
            int pt_index = get_pt_index(vaddr, i);
            pt_entry_t pt_entry = pgdir[pt_index];
            if(!(pt_entry & PTE_V))
            {
                if(create)
                {
                    if(create_ptd_page(free_mem, &pgdir[pt_index]) < 0)
                        return NULL;
                    else
                        pt_entry = pgdir[pt_index];
                }
                else
                    printf("KERNEL MODULE: walk_enclave_pt fault\n");
            }
            pgdir = (pt_entry_t*)pte2va(pt_entry);
        }
     
        return &pgdir[get_pt_index(vaddr, RISCV_PT_LEVEL-1)];
    }

此函数遍历页表层次结构，并在需要时创建新的页表项，通过控制存在的内存映射来强制内存隔离。

参考：`penglai-enclave-page.c#L122-L156 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/penglai-enclave-page.c#L122-L156>`_

带保护的内存映射
^^^^^^^^^^^^^^^^^

在为飞地映射内存时，蓬莱应用特定的权限标志来控制访问：

.. code-block:: c

    #define ENCLAVE_USER_PAGE PTE_D | PTE_A | PTE_R | PTE_X | PTE_W | PTE_U
    #define ENCLAVE_STACK_PAGE PTE_D | PTE_A | PTE_R | PTE_W | PTE_U
    #define ENCLAVE_UNTRUSTED_PAGE PTE_D | PTE_A | PTE_R | PTE_W | PTE_U
    #define ENCLAVE_KBUFFER_PAGE PTE_D | PTE_A | PTE_R | PTE_W | PTE_U

这些权限组合定义了不同类型页面上允许的操作（读、写、执行）：

- ``ENCLAVE_USER_PAGE``：用户模式下代码和数据的完全权限（RWX）
- ``ENCLAVE_STACK_PAGE``：堆栈内存的读写权限
- ``ENCLAVE_UNTRUSTED_PAGE``：与宿主共享内存的读写权限
- ``ENCLAVE_KBUFFER_PAGE``：内核缓冲区通信的读写权限

参考：`penglai-enclave-page.h#L26-L29 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/penglai-enclave-page.h#L26-L29>`_

内存分配和映射
^^^^^^^^^^^^^^^

当需要分配飞地内存时，系统使用以下函数：

.. code-block:: c

    vaddr_t enclave_alloc_page(enclave_mem_t*enclave_mem, vaddr_t vaddr, unsigned long flags)
    {
        vaddr_t free_page = get_free_mem(enclave_mem->free_mem);
        pt_entry_t *pte = walk_enclave_pt(enclave_mem->free_mem, enclave_mem -> enclave_root_pt, vaddr, true);
        *pte = ptd_create(free_page) | flags | PTE_V;
     
        return free_page;
    }

此函数从飞地的内存池中分配一个空闲页，创建具有指定权限标志的页表映射，并返回分配页的物理地址。

参考：`penglai-enclave-page.c#L177-L184 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/penglai-enclave-page.c#L177-L184>`_

对于直接的虚拟到物理映射：

.. code-block:: c

    vaddr_t map_va2pa(enclave_mem_t* enclave_mem, vaddr_t vaddr, paddr_t paddr, unsigned long flags)
    {
        pt_entry_t *pte = walk_enclave_pt(enclave_mem->free_mem, enclave_mem -> enclave_root_pt, vaddr, true);
        *pte = ptd_create(paddr) | flags | PTE_V;
        return vaddr;
    }

此函数创建一个虚拟地址和物理地址之间的直接映射，并带有指定的保护标志。

参考：`penglai-enclave-page.c#L186-L191 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/penglai-enclave-page.c#L186-L191>`_

宿主-飞地内存交互
-------------------

宿主应用通过在 ``penglai-enclave.h`` 中定义的受控接口与飞地内存交互。飞地由 ``PLenclave`` 结构表示：

.. code-block:: c

    struct PLenclave
    {
      struct elf_args *elffile;
      int eid;
      int fd;
      struct  penglai_enclave_user_param user_param;
      struct penglai_enclave_attest_param attest_param;
    };

宿主应用可以使用以下函数创建、运行和销毁飞地：

- ``PLenclave_create``：创建具有隔离内存的飞地
- ``PLenclave_run``：执行飞地代码
- ``PLenclave_destroy``：终止飞地并回收其内存

这些函数确保在整个飞地生命周期中保持内存隔离。

参考：`penglai-enclave.h#L21-L28 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/penglai-enclave.h#L21-L28>`_, `penglai-enclave.h#L30-L38 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/penglai-enclave.h#L30-L38>`_

内存隔离保证
-------------

蓬莱的内存隔离机制提供以下保证：

1. **机密性**：飞地内存不能被外部实体读取，保护敏感数据
2. **完整性**：飞地内存不能被外部实体修改，防止代码注入或数据篡改
3. **受控共享**：宿主与飞地之间的数据交换仅通过明确共享的内存区域进行

结论
-----

蓬莱飞地中的内存隔离通过硬件强制的页保护机制和精心的软件设计相结合来实现。通过利用RISC-V架构的内存保护特性，蓬莱提供了强大的隔离保证，构成了其安全模型的基础。

理解内存隔离的工作原理对于开发安全的飞地应用至关重要，因为它定义了系统内信任和非信任组件之间的边界。

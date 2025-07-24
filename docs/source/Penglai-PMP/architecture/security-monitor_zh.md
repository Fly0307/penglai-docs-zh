# OpenSBI安全监控器详解

Penglai安全监控器是整个TEE系统的核心组件，运行在RISC-V的M-Mode特权级别，负责飞地的生命周期管理、内存保护、上下文切换等关键安全功能。

## 概述

### 安全监控器的职责

安全监控器作为可信计算基(TCB)的核心，承担以下关键职责：

1. **飞地生命周期管理**: 创建、运行、停止、销毁飞地
2. **内存保护**: 配置和管理sPMP硬件保护机制
3. **上下文切换**: 在Host和飞地之间安全切换
4. **远程认证**: 生成和验证飞地的度量报告
5. **资源管理**: 管理安全内存池和系统资源
6. **异常处理**: 处理飞地运行时异常

### 设计目标

- **安全性**: 保证飞地的隔离性和完整性
- **性能**: 最小化TEE操作的性能开销
- **可扩展性**: 支持大量并发飞地
- **可移植性**: 支持不同的RISC-V硬件平台

## 代码组织结构

### 目录结构

```
opensbi-1.2/
├── include/sm/              # 安全监控器头文件
│   ├── sm.h                # 主要接口定义
│   ├── enclave.h           # 飞地结构和接口
│   ├── pmp.h               # PMP配置接口
│   ├── thread.h            # 线程状态管理
│   ├── vm.h                # 虚拟内存管理
│   ├── attest.h            # 远程认证接口
│   ├── utils.h             # 工具函数
│   ├── math.h              # 数学运算
│   ├── print.h             # 调试输出
│   └── platform/           # 平台相关实现
│       ├── pmp/            # 标准PMP平台
│       └── spmp/           # sPMP扩展平台
├── lib/sbi/sm/             # 安全监控器实现
│   ├── sm.c                # 主要功能实现
│   ├── enclave.c           # 飞地管理实现
│   ├── pmp.c               # PMP配置实现
│   ├── thread.c            # 线程状态管理
│   ├── attest.c            # 远程认证实现
│   └── utils.c             # 工具函数实现
└── lib/sbi/sbi_ecall_penglai.c  # SBI调用处理
```

### 核心模块关系

```mermaid
graph TD
    A[SBI调用处理] --> B[飞地管理]
    A --> C[内存管理]
    B --> D[线程状态管理]
    B --> E[生命周期管理]
    C --> F[PMP配置]
    C --> G[安全内存分配]
    F --> H[平台抽象层]
    H --> I[硬件接口]
    E --> J[远程认证]
    
    subgraph "平台相关"
        H
        I
    end
    
    subgraph "核心功能"
        B
        C
        D
        E
    end
```

## SBI接口设计

### Host SBI调用

安全监控器为Host端提供以下SBI调用接口：

```c
// Host SBI调用号定义
#define SBI_MM_INIT            100  // 初始化内存管理器
#define SBI_CREATE_ENCLAVE      99  // 创建飞地
#define SBI_ATTEST_ENCLAVE      98  // 生成认证报告
#define SBI_RUN_ENCLAVE         97  // 运行飞地
#define SBI_STOP_ENCLAVE        96  // 停止飞地
#define SBI_RESUME_ENCLAVE      95  // 恢复飞地
#define SBI_DESTROY_ENCLAVE     94  // 销毁飞地
#define SBI_ALLOC_ENCLAVE_MM    93  // 分配飞地内存
#define SBI_MEMORY_EXTEND       92  // 扩展内存
#define SBI_MEMORY_RECLAIM      91  // 回收内存
#define SBI_FREE_ENCLAVE_MEM    90  // 释放飞地内存
#define SBI_DEBUG_PRINT         88  // 调试输出
```

### 飞地SBI调用

飞地内部可以使用以下SBI调用：

```c
// 飞地SBI调用号定义
#define SBI_EXIT_ENCLAVE        99  // 退出飞地
#define SBI_ENCLAVE_OCALL       98  // 发起OCALL
#define SBI_GET_KEY             88  // 获取密钥
```

### SBI调用处理流程

```c
static int sbi_ecall_penglai_host_handler(
    unsigned long extid, 
    unsigned long funcid,
    const struct sbi_trap_regs *regs, 
    unsigned long *out_val,
    struct sbi_trap_info *out_trap)
{
    uintptr_t ret = 0;
    
    // 更新指令指针
    ((struct sbi_trap_regs *)regs)->mepc += 4;
    
    switch (funcid) {
        case SBI_SM_INIT:
            ret = sm_mm_init(regs->a0, regs->a1);
            break;
        case SBI_CREATE_ENCLAVE:
            ret = sm_create_enclave(regs->a0, regs->a1);
            break;
        case SBI_RUN_ENCLAVE:
            ret = sm_run_enclave((uintptr_t *)regs, regs->a0);
            break;
        // ... 其他调用处理
        default:
            ret = SBI_ENOTSUPP;
    }
    
    *out_val = ret;
    return ret;
}
```

## 飞地管理

### 飞地数据结构

```c
struct enclave_t {
    unsigned int eid;                    // 飞地ID
    enclave_state_t state;               // 当前状态
    
    // 内存管理
    unsigned long paddr;                 // 物理基地址
    unsigned long size;                  // 内存大小
    unsigned long free_mem;              // 可用内存地址
    unsigned long* enclave_mem_metadata_page; // 元数据页
    
    // 页表管理
    unsigned long* root_page_table;      // 根页表
    unsigned long host_ptbr;             // Host页表基址
    
    // 程序信息
    unsigned long entry_point;           // 入口点
    
    // 共享内存
    unsigned long kbuffer;               // 内核缓冲区
    unsigned long kbuffer_paddr;         // 缓冲区物理地址
    unsigned long kbuffer_size;          // 缓冲区大小
    
    // OCALL支持
    unsigned long* ocall_func_id;        // OCALL函数ID
    unsigned long* ocall_arg0;           // OCALL参数0
    unsigned long* ocall_arg1;           // OCALL参数1
    unsigned long* ocall_syscall_num;    // 系统调用号
    
    // 非可信内存
    unsigned long untrusted_ptr;         // 非可信内存指针
    unsigned long untrusted_ptr_paddr;   // 物理地址
    unsigned long untrusted_size;        // 大小
    
    // 安全认证
    unsigned char hash[HASH_SIZE];       // 飞地哈希
    unsigned char signer[HASH_SIZE];     // 签名者哈希
    
    // 线程状态
    struct thread_state_t thread_context; // 线程上下文
};
```

### 飞地状态管理

```c
typedef enum {
    DESTROYED = -1,  // 已销毁
    INVALID = 0,     // 无效状态
    FRESH = 1,       // 新创建
    RUNNABLE,        // 可运行
    RUNNING,         // 正在运行
    STOPPED,         // 已停止
} enclave_state_t;
```

### 飞地生命周期

```mermaid
stateDiagram-v2
    [*] --> FRESH: sm_create_enclave
    FRESH --> RUNNABLE: 初始化完成
    RUNNABLE --> RUNNING: sm_run_enclave
    RUNNING --> RUNNABLE: 正常退出
    RUNNING --> STOPPED: sm_stop_enclave
    STOPPED --> RUNNING: sm_resume_enclave
    RUNNABLE --> DESTROYED: sm_destroy_enclave
    RUNNING --> DESTROYED: sm_destroy_enclave
    STOPPED --> DESTROYED: sm_destroy_enclave
    DESTROYED --> [*]
```

## 内存管理

### 安全内存池

安全监控器维护一个安全内存池，用于分配飞地使用的内存：

```c
struct link_mem_t {
    unsigned long mem_size;              // 内存块大小
    unsigned long slab_size;             // 分片大小
    unsigned long slab_num;              // 分片数量
    char* addr;                          // 内存地址
    struct link_mem_t* next_link_mem;    // 下一个内存块
};
```

### 内存分配算法

```c
struct link_mem_t* init_mem_link(unsigned long mem_size, unsigned long slab_size) {
    struct link_mem_t* head = (struct link_mem_t*)sm_alloc(sizeof(struct link_mem_t));
    
    head->mem_size = mem_size;
    head->slab_size = slab_size;
    head->slab_num = mem_size / slab_size;
    head->addr = (char*)sm_alloc(mem_size);
    head->next_link_mem = NULL;
    
    return head;
}
```

### 动态内存扩展

```c
uintptr_t sm_memory_extend(uintptr_t paddr, unsigned long size) {
    // 1. 验证物理地址和大小
    if (!is_valid_memory_region(paddr, size)) {
        return ENCLAVE_ERROR;
    }
    
    // 2. 添加到安全内存池
    if (add_to_memory_pool(paddr, size) < 0) {
        return ENCLAVE_ERROR;
    }
    
    // 3. 配置PMP保护
    if (configure_memory_protection(paddr, size) < 0) {
        return ENCLAVE_ERROR;
    }
    
    return ENCLAVE_SUCCESS;
}
```

## PMP配置管理

### PMP寄存器操作

```c
#define PMP_SET(num, cfg_index, pmpaddr, pmpcfg) do { \
    uintptr_t oldcfg = csr_read(CSR_PMPCFG##cfg_index); \
    pmpcfg |= (oldcfg & ~((uintptr_t)PMPCFG_BITS << \
              (uintptr_t)PMPCFG_BIT_NUM*(num%PMP_PER_CFG_REG))); \
    asm volatile ("la t0, 1f\n\t" \
                  "csrrw t0, mtvec, t0\n\t" \
                  "csrw pmpaddr"#num", %0\n\t" \
                  "csrw pmpcfg"#cfg_index", %1\n\t" \
                  "sfence.vma\n\t" \
                  ".align 2\n\t" \
                  "1: csrw mtvec, t0 \n\t" \
                  : : "r" (pmpaddr), "r" (pmpcfg) : "t0"); \
} while(0)
```

### PMP配置结构

```c
struct pmp_config_t {
    uintptr_t paddr;        // 物理地址
    unsigned long size;     // 区域大小
    uintptr_t perm;         // 权限 (R/W/X)
    uintptr_t mode;         // 模式 (TOR/NA4/NAPOT)
};
```

### 多核PMP同步

```c
void set_pmp_and_sync(int pmp_idx, struct pmp_config_t config) {
    struct pmp_data_t pmp_data;
    
    // 初始化PMP数据
    SBI_PMP_DATA_INIT(&pmp_data, config, pmp_idx, current_hartid());
    
    // 设置本地PMP
    set_pmp(pmp_idx, config);
    
    // 向其他Hart发送IPI进行同步
    sbi_ipi_send_many(&pmp_data.smask, SBI_IPI_EVENT_PMP_SYNC, 
                      (unsigned long)&pmp_data);
}
```

## 上下文切换

### 线程状态结构

```c
struct thread_state_t {
    // 通用寄存器
    unsigned long ra, sp, gp, tp;
    unsigned long t0, t1, t2;
    unsigned long s0, s1;
    unsigned long a0, a1, a2, a3, a4, a5, a6, a7;
    unsigned long s2, s3, s4, s5, s6, s7, s8, s9, s10, s11;
    unsigned long t3, t4, t5, t6;
    
    // 程序计数器
    unsigned long epc;
    
    // 状态寄存器
    unsigned long sstatus;
    unsigned long sbadaddr;
    unsigned long scause;
    
    // 页表基址
    unsigned long satp;
};
```

### Host到飞地切换

```c
static void switch_to_enclave_ptbr(struct thread_state_t* thread, uintptr_t ptbr) {
    // 1. 保存Host寄存器状态
    save_host_context(thread);
    
    // 2. 配置飞地专用PMP
    configure_enclave_pmp();
    
    // 3. 切换页表基址寄存器
    csr_write(CSR_SATP, ptbr);
    
    // 4. 刷新TLB
    asm volatile("sfence.vma");
    
    // 5. 加载飞地寄存器状态
    load_enclave_context(thread);
}
```

### 飞地到Host切换

```c
static void switch_to_host_ptbr(struct thread_state_t* thread, uintptr_t ptbr) {
    // 1. 保存飞地寄存器状态
    save_enclave_context(thread);
    
    // 2. 清理敏感寄存器
    clear_sensitive_registers();
    
    // 3. 恢复Host PMP配置
    restore_host_pmp();
    
    // 4. 切换页表基址寄存器
    csr_write(CSR_SATP, ptbr);
    
    // 5. 刷新TLB
    asm volatile("sfence.vma");
    
    // 6. 加载Host寄存器状态
    load_host_context(thread);
}
```

## 远程认证

### 度量计算

```c
void calculate_enclave_hash(struct enclave_t* enclave) {
    SM3_CTX ctx;
    
    // 初始化哈希上下文
    sm3_init(&ctx);
    
    // 添加飞地代码段
    sm3_update(&ctx, (unsigned char*)enclave->paddr, enclave->size);
    
    // 添加配置信息
    sm3_update(&ctx, (unsigned char*)&enclave->entry_point, sizeof(enclave->entry_point));
    
    // 完成哈希计算
    sm3_final(enclave->hash, &ctx);
}
```

### 认证报告生成

```c
uintptr_t sm_attest_enclave(uintptr_t enclave_id, uintptr_t report_ptr, uintptr_t nonce) {
    struct enclave_t* enclave = get_enclave(enclave_id);
    struct attestation_report_t report;
    
    if (!enclave || enclave->state != RUNNABLE) {
        return ENCLAVE_ERROR;
    }
    
    // 构建认证报告
    report.enclave_hash = enclave->hash;
    report.signer_hash = enclave->signer;
    report.nonce = nonce;
    report.timestamp = get_timestamp();
    
    // 签名报告
    sign_report(&report);
    
    // 复制到用户空间
    if (copy_to_user(report_ptr, &report, sizeof(report)) < 0) {
        return ENCLAVE_ERROR;
    }
    
    return ENCLAVE_SUCCESS;
}
```

## 异常处理

### 定时器中断处理

```c
uintptr_t sm_do_timer_irq(uintptr_t *regs, uintptr_t mcause, uintptr_t mepc) {
    int eid = get_enclave_id();
    
    if (eid < 0) {
        // 不在飞地中，直接转发给Host
        return forward_to_host(regs, mcause, mepc);
    }
    
    struct enclave_t* enclave = get_enclave(eid);
    if (!enclave) {
        return ENCLAVE_ERROR;
    }
    
    // 保存飞地状态
    save_enclave_state(enclave, regs);
    
    // 退出到Host处理定时器中断
    exit_enclave_world();
    
    return ENCLAVE_TIMER_IRQ;
}
```

### 页面错误处理

```c
uintptr_t handle_page_fault(uintptr_t *regs, uintptr_t cause, uintptr_t addr) {
    int eid = get_enclave_id();
    
    if (eid < 0) {
        // Host页面错误，转发处理
        return forward_to_host(regs, cause, addr);
    }
    
    struct enclave_t* enclave = get_enclave(eid);
    
    // 检查访问地址是否在飞地内存范围内
    if (!is_enclave_address(enclave, addr)) {
        // 非法访问，终止飞地
        return destroy_enclave_on_violation(enclave);
    }
    
    // 合法的飞地页面错误，进行处理
    return handle_enclave_page_fault(enclave, addr, cause);
}
```

## 性能优化

### 快速路径优化

```c
// 针对常见操作的快速路径
static inline uintptr_t fast_enclave_run(struct enclave_t* enclave) {
    // 跳过不必要的检查，直接进行上下文切换
    if (likely(enclave->state == RUNNABLE)) {
        return quick_context_switch(enclave);
    }
    
    // 回退到完整的处理流程
    return full_enclave_run(enclave);
}
```

### 批量操作优化

```c
void batch_pmp_update(struct pmp_config_t* configs, int count) {
    // 批量更新多个PMP配置，减少TLB刷新次数
    for (int i = 0; i < count; i++) {
        set_pmp_without_flush(i, configs[i]);
    }
    
    // 单次TLB刷新
    asm volatile("sfence.vma");
}
```

## 调试支持

### 调试输出

```c
#define printm(fmt, ...) \
    do { \
        if (DEBUG_ENABLED) { \
            sbi_printf("[SM@%u] " fmt, current_hartid(), ##__VA_ARGS__); \
        } \
    } while(0)
```

### 状态转储

```c
void dump_enclave_state(struct enclave_t* enclave) {
    printm("Enclave %d state dump:\n", enclave->eid);
    printm("  State: %d\n", enclave->state);
    printm("  Memory: 0x%lx - 0x%lx\n", enclave->paddr, enclave->paddr + enclave->size);
    printm("  Entry: 0x%lx\n", enclave->entry_point);
    printm("  SATP: 0x%lx\n", enclave->thread_context.satp);
}
```

# sPMP硬件扩展详解

sPMP (scalable Physical Memory Protection) 是RISC-V架构的硬件扩展，为Penglai-PMP系统提供可扩展的物理内存保护机制。本文档详细介绍sPMP的设计原理、硬件特性和实现细节。

## 概述

### 什么是sPMP

sPMP是对RISC-V标准PMP(Physical Memory Protection)机制的扩展，旨在解决标准PMP在可扩展性方面的限制。标准PMP只提供16个保护区域，难以满足大规模TEE应用的需求。sPMP通过硬件扩展，支持更多的内存保护区域和更细粒度的访问控制。

### 设计目标

1. **可扩展性**: 支持大量并发的内存保护区域
2. **性能**: 硬件级别的内存访问检查，最小化性能开销
3. **灵活性**: 支持动态配置和管理保护区域
4. **兼容性**: 向后兼容标准RISC-V PMP机制

## 标准PMP vs sPMP

### 标准PMP限制

| 限制 | 标准PMP | 影响 |
|------|---------|------|
| 保护区域数量 | 16个 | 无法支持大量飞地 |
| 配置复杂度 | 高 | 管理困难 |
| 动态配置 | 有限 | 运行时扩展困难 |
| 地址对齐 | 严格 | 内存利用率低 |

### sPMP改进

| 特性 | sPMP改进 | 优势 |
|------|----------|------|
| 保护区域数量 | 可扩展(数百个) | 支持大规模部署 |
| 配置接口 | 简化API | 易于管理 |
| 动态管理 | 完全支持 | 灵活的运行时配置 |
| 地址对齐 | 灵活对齐 | 提高内存利用率 |

## sPMP硬件架构

### 硬件组件

```
sPMP硬件架构
├── 配置寄存器组
│   ├── sPMP配置表
│   ├── 区域描述符
│   └── 状态寄存器
├── 地址转换单元
│   ├── 地址匹配器
│   ├── 权限检查器
│   └── 访问控制器
├── 缓存子系统
│   ├── TLB集成
│   ├── 配置缓存
│   └── 快速查找表
└── 中断和异常
    ├── 访问违规检测
    ├── 配置错误处理
    └── 调试支持
```

### 寄存器扩展

```c
// sPMP配置寄存器 (扩展CSR空间)
#define CSR_SPMPCTL         0x1A0   // sPMP控制寄存器
#define CSR_SPMPCFG_BASE    0x1A8   // sPMP配置基址
#define CSR_SPMPADDR_BASE   0x1B0   // sPMP地址基址

// sPMP状态寄存器
#define CSR_SPMPSTATUS      0x1C0   // sPMP状态
#define CSR_SPMPCOUNT       0x1C1   // 活跃区域计数
#define CSR_SPMPERR         0x1C2   // 错误状态
```

### 内存保护区域描述符

```c
struct spmp_region_desc {
    uintptr_t base_addr;        // 基址 (4KB对齐)
    uintptr_t size;             // 大小 (4KB的倍数)
    uint32_t  permissions;      // 权限标志
    uint32_t  attributes;       // 扩展属性
    uint32_t  owner_id;         // 所有者ID (飞地ID)
    uint32_t  flags;            // 控制标志
};
```

## sPMP编程模型

### 权限标志

```c
// 基本权限
#define SPMP_PERM_READ      0x01    // 读权限
#define SPMP_PERM_WRITE     0x02    // 写权限
#define SPMP_PERM_EXEC      0x04    // 执行权限

// 扩展权限
#define SPMP_PERM_ATOMIC    0x08    // 原子操作权限
#define SPMP_PERM_CACHED    0x10    // 可缓存权限
#define SPMP_PERM_SHARED    0x20    // 共享权限

// 特权级别权限
#define SPMP_PERM_USER      0x40    // 用户态访问
#define SPMP_PERM_SUPER     0x80    // 监管态访问
#define SPMP_PERM_MACHINE   0x100   // 机器态访问
```

### 区域类型

```c
typedef enum {
    SPMP_REGION_PRIVATE,        // 私有区域 (飞地专用)
    SPMP_REGION_SHARED,         // 共享区域 (Host-飞地)
    SPMP_REGION_DEVICE,         // 设备映射区域
    SPMP_REGION_RESERVED        // 保留区域
} spmp_region_type_t;
```

## sPMP操作接口

### 区域配置

```c
// sPMP区域配置结构
struct spmp_config {
    uintptr_t base;             // 基址
    size_t size;                // 大小
    uint32_t permissions;       // 权限
    spmp_region_type_t type;    // 类型
    uint32_t owner_id;          // 所有者
};

// 配置sPMP区域
int spmp_configure_region(int region_id, struct spmp_config *config) {
    // 1. 验证参数
    if (!is_valid_region_id(region_id) || !config) {
        return -EINVAL;
    }
    
    // 2. 检查地址对齐
    if (!is_aligned(config->base, PAGE_SIZE) || 
        !is_aligned(config->size, PAGE_SIZE)) {
        return -EINVAL;
    }
    
    // 3. 检查权限
    if (!is_valid_permissions(config->permissions)) {
        return -EINVAL;
    }
    
    // 4. 写入硬件寄存器
    csr_write(CSR_SPMPADDR_BASE + region_id * 2, config->base >> 12);
    csr_write(CSR_SPMPADDR_BASE + region_id * 2 + 1, 
              (config->base + config->size - 1) >> 12);
    csr_write(CSR_SPMPCFG_BASE + region_id, 
              config->permissions | (config->type << 16) | 
              (config->owner_id << 20));
    
    // 5. 刷新TLB
    asm volatile("sfence.vma");
    
    return 0;
}
```

### 动态管理

```c
// 分配新的sPMP区域
int spmp_alloc_region(struct spmp_config *config) {
    int region_id;
    
    // 1. 查找空闲区域
    region_id = find_free_region();
    if (region_id < 0) {
        return -ENOSPC;
    }
    
    // 2. 配置区域
    if (spmp_configure_region(region_id, config) < 0) {
        return -EINVAL;
    }
    
    // 3. 标记为已使用
    mark_region_used(region_id);
    
    return region_id;
}

// 释放sPMP区域
int spmp_free_region(int region_id) {
    // 1. 验证区域ID
    if (!is_valid_region_id(region_id)) {
        return -EINVAL;
    }
    
    // 2. 清除硬件配置
    csr_write(CSR_SPMPCFG_BASE + region_id, 0);
    csr_write(CSR_SPMPADDR_BASE + region_id * 2, 0);
    csr_write(CSR_SPMPADDR_BASE + region_id * 2 + 1, 0);
    
    // 3. 刷新TLB
    asm volatile("sfence.vma");
    
    // 4. 标记为空闲
    mark_region_free(region_id);
    
    return 0;
}
```

## 内存访问检查流程

### 硬件检查流程

```mermaid
flowchart TD
    A[内存访问请求] --> B{地址转换}
    B --> C[查找匹配的sPMP区域]
    C --> D{找到区域?}
    D -->|否| E[检查默认策略]
    D -->|是| F[检查权限]
    E --> G{允许访问?}
    F --> H{权限匹配?}
    G -->|是| I[允许访问]
    G -->|否| J[触发异常]
    H -->|是| K[检查所有者]
    H -->|否| J
    K --> L{所有者匹配?}
    L -->|是| I
    L -->|否| J
    
    I --> M[完成访问]
    J --> N[PMP违规异常]
```

### 软件处理

```c
// sPMP访问检查
int spmp_check_access(uintptr_t addr, size_t size, uint32_t permissions, 
                      uint32_t current_owner) {
    int region_id;
    struct spmp_region_desc desc;
    
    // 1. 查找包含此地址的区域
    region_id = spmp_find_region(addr, size);
    if (region_id < 0) {
        // 未找到匹配区域，使用默认策略
        return check_default_policy(addr, size, permissions);
    }
    
    // 2. 获取区域描述符
    if (spmp_get_region_desc(region_id, &desc) < 0) {
        return -EFAULT;
    }
    
    // 3. 检查权限
    if ((desc.permissions & permissions) != permissions) {
        return -EACCES;
    }
    
    // 4. 检查所有者
    if (desc.owner_id != current_owner && desc.owner_id != SPMP_OWNER_ANY) {
        return -EACCES;
    }
    
    return 0;
}
```

## 性能优化

### 硬件优化

1. **并行查找**: 支持多个地址同时进行sPMP检查
2. **缓存机制**: 缓存最近使用的配置，减少寄存器访问
3. **预取**: 预测性加载相关的保护配置
4. **流水线**: 将权限检查集成到CPU流水线中

### 软件优化

```c
// sPMP区域缓存
struct spmp_cache_entry {
    uintptr_t start_addr;
    uintptr_t end_addr;
    uint32_t permissions;
    uint32_t owner_id;
    bool valid;
};

static struct spmp_cache_entry spmp_cache[SPMP_CACHE_SIZE];

// 快速权限检查 (使用缓存)
static inline int spmp_fast_check(uintptr_t addr, uint32_t permissions, 
                                  uint32_t owner) {
    struct spmp_cache_entry *entry;
    int i;
    
    // 查找缓存
    for (i = 0; i < SPMP_CACHE_SIZE; i++) {
        entry = &spmp_cache[i];
        if (entry->valid && 
            addr >= entry->start_addr && 
            addr < entry->end_addr) {
            
            // 检查权限和所有者
            if ((entry->permissions & permissions) == permissions &&
                (entry->owner_id == owner || entry->owner_id == SPMP_OWNER_ANY)) {
                return 0;
            } else {
                return -EACCES;
            }
        }
    }
    
    // 缓存未命中，执行完整检查
    return spmp_check_access(addr, 1, permissions, owner);
}
```

## 多核支持

### 配置同步

```c
// 跨核sPMP配置同步
struct spmp_sync_data {
    int region_id;
    struct spmp_config config;
    int operation; // CONFIG, FREE, UPDATE
};

void spmp_sync_across_cores(struct spmp_sync_data *data) {
    // 1. 发送IPI到所有其他核心
    sbi_ipi_send_many(cpu_online_mask, SBI_IPI_EVENT_SPMP_SYNC, 
                      (unsigned long)data);
    
    // 2. 等待所有核心完成同步
    while (!spmp_sync_completed()) {
        cpu_relax();
    }
}

// IPI处理函数
void handle_spmp_sync_ipi(struct spmp_sync_data *data) {
    switch (data->operation) {
        case SPMP_OP_CONFIG:
            spmp_configure_region(data->region_id, &data->config);
            break;
        case SPMP_OP_FREE:
            spmp_free_region(data->region_id);
            break;
        case SPMP_OP_UPDATE:
            spmp_update_region(data->region_id, &data->config);
            break;
    }
    
    // 标记同步完成
    spmp_mark_sync_done();
}
```

### 核心本地优化

```c
// 每核心sPMP状态
DEFINE_PER_CPU(struct spmp_cpu_state, spmp_state);

struct spmp_cpu_state {
    int active_regions[MAX_ACTIVE_REGIONS];
    int num_active;
    struct spmp_cache_entry cache[SPMP_CACHE_SIZE];
    unsigned long last_flush_time;
};

// 获取当前核心的sPMP状态
static struct spmp_cpu_state *get_spmp_state(void) {
    return this_cpu_ptr(&spmp_state);
}
```

## 调试和诊断

### 调试寄存器

```c
// sPMP调试接口
#define CSR_SPMPDBG         0x1D0   // 调试控制
#define CSR_SPMPDBG_ADDR    0x1D1   // 调试地址
#define CSR_SPMPDBG_INFO    0x1D2   // 调试信息

// 调试模式标志
#define SPMP_DBG_ENABLE     0x01    // 启用调试
#define SPMP_DBG_TRACE      0x02    // 跟踪访问
#define SPMP_DBG_BREAK      0x04    // 访问断点
```

### 诊断工具

```c
// 转储sPMP配置
void spmp_dump_config(void) {
    int i;
    struct spmp_region_desc desc;
    
    printk("sPMP Configuration Dump:\n");
    printk("Region | Base Addr | End Addr  | Permissions | Owner | Type\n");
    printk("-------|-----------|-----------|-------------|-------|------\n");
    
    for (i = 0; i < MAX_SPMP_REGIONS; i++) {
        if (spmp_get_region_desc(i, &desc) == 0) {
            printk("%6d | %08lx  | %08lx  | %08x    | %5d | %s\n",
                   i, desc.base_addr, desc.base_addr + desc.size,
                   desc.permissions, desc.owner_id,
                   spmp_type_to_string(desc.attributes & 0xF));
        }
    }
}

// 统计信息
void spmp_print_stats(void) {
    struct spmp_stats stats;
    
    spmp_get_stats(&stats);
    
    printk("sPMP Statistics:\n");
    printk("  Active regions: %d/%d\n", stats.active_regions, MAX_SPMP_REGIONS);
    printk("  Cache hits: %lu\n", stats.cache_hits);
    printk("  Cache misses: %lu\n", stats.cache_misses);
    printk("  Violations: %lu\n", stats.violations);
    printk("  Sync operations: %lu\n", stats.sync_ops);
}
```

## 与Penglai集成

### 平台抽象层

```c
// Penglai sPMP平台实现
struct platform_ops spmp_platform_ops = {
    .init = spmp_platform_init,
    .configure_region = spmp_configure_enclave_region,
    .free_region = spmp_free_enclave_region,
    .check_access = spmp_check_enclave_access,
    .sync_config = spmp_sync_enclave_config,
};

// 初始化sPMP平台
int spmp_platform_init(void) {
    // 1. 检测sPMP硬件支持
    if (!spmp_hardware_present()) {
        return -ENODEV;
    }
    
    // 2. 初始化全局配置
    spmp_init_global_config();
    
    // 3. 设置默认策略
    spmp_set_default_policy();
    
    // 4. 初始化每核心状态
    spmp_init_percpu_state();
    
    return 0;
}
```

### 飞地内存保护

```c
// 为飞地配置sPMP保护
int configure_enclave_spmp_protection(struct enclave_t *enclave) {
    struct spmp_config config;
    int region_id;
    
    // 1. 配置飞地代码段
    config.base = enclave->paddr;
    config.size = enclave->code_size;
    config.permissions = SPMP_PERM_READ | SPMP_PERM_EXEC;
    config.type = SPMP_REGION_PRIVATE;
    config.owner_id = enclave->eid;
    
    region_id = spmp_alloc_region(&config);
    if (region_id < 0) {
        return region_id;
    }
    enclave->spmp_regions[0] = region_id;
    
    // 2. 配置飞地数据段
    config.base = enclave->paddr + enclave->code_size;
    config.size = enclave->data_size;
    config.permissions = SPMP_PERM_READ | SPMP_PERM_WRITE;
    
    region_id = spmp_alloc_region(&config);
    if (region_id < 0) {
        spmp_free_region(enclave->spmp_regions[0]);
        return region_id;
    }
    enclave->spmp_regions[1] = region_id;
    
    // 3. 配置共享内存区域
    if (enclave->shared_mem_size > 0) {
        config.base = enclave->shared_mem_paddr;
        config.size = enclave->shared_mem_size;
        config.permissions = SPMP_PERM_READ | SPMP_PERM_WRITE | SPMP_PERM_SHARED;
        config.type = SPMP_REGION_SHARED;
        
        region_id = spmp_alloc_region(&config);
        if (region_id < 0) {
            // 清理已分配的区域
            spmp_free_region(enclave->spmp_regions[0]);
            spmp_free_region(enclave->spmp_regions[1]);
            return region_id;
        }
        enclave->spmp_regions[2] = region_id;
    }
    
    return 0;
}
```

## 未来发展

### 硬件演进方向

1. **更高密度**: 支持数千个并发保护区域
2. **更细粒度**: 字节级别的访问控制
3. **智能缓存**: AI辅助的预测缓存
4. **低功耗**: 针对移动和嵌入式设备的优化

### 软件生态

1. **编译器支持**: 自动插入sPMP保护
2. **调试工具**: 可视化sPMP配置和访问模式
3. **性能分析**: sPMP开销分析工具
4. **标准化**: 推动sPMP成为RISC-V标准扩展

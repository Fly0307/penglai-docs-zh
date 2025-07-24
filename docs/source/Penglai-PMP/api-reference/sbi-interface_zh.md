# SBI接口参考

本文档详细描述了Penglai安全监控器提供的SBI (Supervisor Binary Interface) 接口。这些接口允许S-Mode的内核驱动与M-Mode的安全监控器进行安全通信。

## 接口概述

Penglai安全监控器为Host端和飞地端分别提供不同的SBI接口：

- **Host SBI接口**: 用于Host端管理飞地生命周期
- **飞地SBI接口**: 用于飞地内部与安全监控器交互

### SBI扩展ID

```c
#define SBI_EXT_PENGLAI_HOST     0x100100  // Host端SBI扩展
#define SBI_EXT_PENGLAI_ENCLAVE  0x100101  // 飞地端SBI扩展
```

## Host SBI接口

### 接口列表

| 函数ID | 接口名称 | 功能描述 |
|--------|----------|----------|
| 100 | SBI_MM_INIT | 初始化安全监控器内存管理 |
| 99 | SBI_CREATE_ENCLAVE | 创建飞地 |
| 98 | SBI_ATTEST_ENCLAVE | 生成认证报告 |
| 97 | SBI_RUN_ENCLAVE | 运行飞地 |
| 96 | SBI_STOP_ENCLAVE | 停止飞地 |
| 95 | SBI_RESUME_ENCLAVE | 恢复飞地 |
| 94 | SBI_DESTROY_ENCLAVE | 销毁飞地 |
| 93 | SBI_ALLOC_ENCLAVE_MM | 分配飞地内存 |
| 92 | SBI_MEMORY_EXTEND | 扩展内存池 |
| 91 | SBI_MEMORY_RECLAIM | 回收内存 |
| 90 | SBI_FREE_ENCLAVE_MEM | 释放飞地内存 |
| 88 | SBI_DEBUG_PRINT | 调试输出 |

### SBI_MM_INIT (100)

初始化Penglai安全监控器的内存管理系统。

#### 函数原型
```c
struct sbiret sbi_mm_init(unsigned long paddr, unsigned long size);
```

#### 参数
- `paddr`: 安全内存池的物理基地址
- `size`: 安全内存池的大小 (字节)

#### 返回值
- `sbiret.error`: 错误码
  - `0`: 成功
  - `-1`: 参数无效
  - `-2`: 内存不足
- `sbiret.value`: 保留，始终为0

#### 使用示例
```c
unsigned long addr = __get_free_pages(GFP_HIGHUSER, DEFAULT_SECURE_PAGES_ORDER);
unsigned long size = 1 << (DEFAULT_SECURE_PAGES_ORDER + RISCV_PGSHIFT);

struct sbiret ret = sbi_ecall(SBI_EXT_PENGLAI_HOST, SBI_MM_INIT, 
                              __pa(addr), size, 0, 0, 0, 0);
if (ret.error) {
    printk("Failed to initialize memory manager: %ld\n", ret.error);
    return ret.error;
}
```

#### 注意事项
- 只能调用一次，重复调用将返回错误
- 必须在其他SBI调用之前执行
- 传入的内存将被安全监控器接管

### SBI_CREATE_ENCLAVE (99)

创建一个新的飞地实例。

#### 函数原型
```c
struct sbiret sbi_create_enclave(unsigned long create_args, bool retry);
```

#### 参数
- `create_args`: 指向`struct enclave_sbi_param_t`的物理地址
- `retry`: 是否在失败时重试

#### 飞地创建参数结构
```c
struct enclave_sbi_param_t {
    unsigned long eid_ptr;           // 飞地ID存储地址
    unsigned long ecall_arg0;        // 飞地内存区域
    unsigned long ecall_arg1;        // 非可信内存区域
    unsigned long ecall_arg2;        // 内核缓冲区物理地址
    unsigned long ecall_arg3;        // 内核缓冲区大小
    unsigned long free_mem;          // 可用内存地址
};
```

#### 返回值
- `sbiret.error`: 错误码
  - `0`: 成功
  - `-1`: 参数无效或飞地创建失败
  - `-2`: 内存不足
  - `-3`: 需要重试
- `sbiret.value`: 新创建的飞地ID

#### 使用示例
```c
struct enclave_sbi_param_t create_param = {
    .eid_ptr = (unsigned long)&enclave->eid,
    .ecall_arg0 = (unsigned long)enclave->enclave_mem,
    .ecall_arg1 = (unsigned long)enclave->untrusted_mem,
    .ecall_arg2 = __pa(enclave->kbuffer),
    .ecall_arg3 = enclave->kbuffer_size,
    .free_mem = enclave->enclave_mem->paddr + PAGE_SIZE
};

struct sbiret ret = sbi_ecall(SBI_EXT_PENGLAI_HOST, SBI_CREATE_ENCLAVE,
                              __pa(&create_param), 0, 0, 0, 0, 0);
if (ret.error) {
    printk("Failed to create enclave: %ld\n", ret.error);
    return ret.error;
}

enclave->eid = ret.value;
```

### SBI_RUN_ENCLAVE (97)

运行指定的飞地。

#### 函数原型
```c
struct sbiret sbi_run_enclave(unsigned long *regs, unsigned long eid);
```

#### 参数
- `regs`: 指向寄存器上下文的指针
- `eid`: 要运行的飞地ID

#### 返回值
- `sbiret.error`: 错误码
  - `0`: 飞地正常退出
  - `1`: 定时器中断
  - `2`: OCALL请求
  - `-1`: 飞地不存在或状态错误
- `sbiret.value`: 退出原因相关的值

#### 使用示例
```c
struct pt_regs *regs = task_pt_regs(current);

struct sbiret ret = sbi_ecall(SBI_EXT_PENGLAI_HOST, SBI_RUN_ENCLAVE,
                              (unsigned long)regs, enclave->eid, 
                              0, 0, 0, 0);

switch (ret.error) {
    case ENCLAVE_SUCCESS:
        // 飞地正常退出
        break;
    case ENCLAVE_TIMER_IRQ:
        // 处理定时器中断
        break;
    case ENCLAVE_OCALL:
        // 处理OCALL请求
        handle_ocall(enclave, ret.value);
        break;
    default:
        printk("Enclave run failed: %ld\n", ret.error);
        break;
}
```

### SBI_STOP_ENCLAVE (96)

停止正在运行的飞地。

#### 函数原型
```c
struct sbiret sbi_stop_enclave(unsigned long *regs, unsigned long eid);
```

#### 参数
- `regs`: 指向寄存器上下文的指针
- `eid`: 要停止的飞地ID

#### 返回值
- `sbiret.error`: 错误码
  - `0`: 成功停止
  - `-1`: 飞地不存在或未在运行
- `sbiret.value`: 保留

#### 使用示例
```c
struct pt_regs *regs = task_pt_regs(current);

struct sbiret ret = sbi_ecall(SBI_EXT_PENGLAI_HOST, SBI_STOP_ENCLAVE,
                              (unsigned long)regs, enclave->eid,
                              0, 0, 0, 0);
if (ret.error) {
    printk("Failed to stop enclave %d: %ld\n", enclave->eid, ret.error);
}
```

### SBI_RESUME_ENCLAVE (95)

恢复被停止的飞地运行。

#### 函数原型
```c
struct sbiret sbi_resume_enclave(unsigned long *regs, unsigned long eid);
```

#### 参数
- `regs`: 指向寄存器上下文的指针
- `eid`: 要恢复的飞地ID

#### 返回值
- 同`SBI_RUN_ENCLAVE`

#### 使用示例
```c
// 处理OCALL后恢复飞地
struct sbiret ret = sbi_ecall(SBI_EXT_PENGLAI_HOST, SBI_RESUME_ENCLAVE,
                              (unsigned long)regs, enclave->eid,
                              0, 0, 0, 0);
```

### SBI_DESTROY_ENCLAVE (94)

销毁飞地并释放相关资源。

#### 函数原型
```c
struct sbiret sbi_destroy_enclave(unsigned long *regs, unsigned long eid);
```

#### 参数
- `regs`: 指向寄存器上下文的指针
- `eid`: 要销毁的飞地ID

#### 返回值
- `sbiret.error`: 错误码
  - `0`: 成功销毁
  - `-1`: 飞地不存在
- `sbiret.value`: 保留

#### 使用示例
```c
struct sbiret ret = sbi_ecall(SBI_EXT_PENGLAI_HOST, SBI_DESTROY_ENCLAVE,
                              (unsigned long)regs, enclave->eid,
                              0, 0, 0, 0);
if (ret.error) {
    printk("Failed to destroy enclave %d: %ld\n", enclave->eid, ret.error);
}
```

### SBI_ATTEST_ENCLAVE (98)

生成飞地的远程认证报告。

#### 函数原型
```c
struct sbiret sbi_attest_enclave(unsigned long eid, 
                                 unsigned long report_ptr,
                                 unsigned long nonce);
```

#### 参数
- `eid`: 飞地ID
- `report_ptr`: 认证报告存储地址的物理地址
- `nonce`: 随机数

#### 返回值
- `sbiret.error`: 错误码
  - `0`: 成功生成报告
  - `-1`: 飞地不存在或状态错误
- `sbiret.value`: 报告大小

#### 使用示例
```c
struct attestation_report report;
unsigned long nonce = get_random_nonce();

struct sbiret ret = sbi_ecall(SBI_EXT_PENGLAI_HOST, SBI_ATTEST_ENCLAVE,
                              enclave->eid, __pa(&report), nonce,
                              0, 0, 0);
if (ret.error) {
    printk("Failed to generate attestation report: %ld\n", ret.error);
    return ret.error;
}

// 将报告复制到用户空间
if (copy_to_user(user_report, &report, sizeof(report))) {
    return -EFAULT;
}
```

### SBI_ALLOC_ENCLAVE_MM (93)

为飞地分配安全内存。

#### 函数原型
```c
struct sbiret sbi_alloc_enclave_mem(unsigned long num_pages);
```

#### 参数
- `num_pages`: 要分配的页面数量

#### 返回值
- `sbiret.error`: 错误码
  - `0`: 成功分配
  - `-2`: 内存不足
  - `-3`: 需要重试
- `sbiret.value`: 分配的内存物理基地址

#### 使用示例
```c
int num_pages = ENCLAVE_DEFAULT_PAGES;

struct sbiret ret = sbi_ecall(SBI_EXT_PENGLAI_HOST, SBI_ALLOC_ENCLAVE_MM,
                              num_pages, 0, 0, 0, 0, 0);
if (ret.error) {
    printk("Failed to allocate enclave memory: %ld\n", ret.error);
    return ret.error;
}

enclave_mem->paddr = ret.value;
enclave_mem->size = num_pages * PAGE_SIZE;
```

### SBI_MEMORY_EXTEND (92)

扩展安全内存池。

#### 函数原型
```c
struct sbiret sbi_memory_extend(unsigned long paddr, unsigned long size);
```

#### 参数
- `paddr`: 新增内存的物理基地址
- `size`: 新增内存的大小

#### 返回值
- `sbiret.error`: 错误码
- `sbiret.value`: 保留

### SBI_FREE_ENCLAVE_MEM (90)

释放飞地内存。

#### 函数原型
```c
struct sbiret sbi_free_enclave_mem(unsigned long size_ptr, unsigned long flag);
```

#### 参数
- `size_ptr`: 指向大小变量的指针
- `flag`: 释放标志
  - `FREE_MAX_MEMORY`: 释放所有内存
  - `FREE_SPEC_MEMORY`: 释放指定大小的内存

#### 返回值
- `sbiret.error`: 错误码
- `sbiret.value`: 释放的内存基地址

## 飞地SBI接口

### 接口列表

| 函数ID | 接口名称 | 功能描述 |
|--------|----------|----------|
| 99 | SBI_EXIT_ENCLAVE | 退出飞地 |
| 98 | SBI_ENCLAVE_OCALL | 发起OCALL |
| 88 | SBI_GET_KEY | 获取派生密钥 |

### SBI_EXIT_ENCLAVE (99)

飞地主动退出到Host。

#### 函数原型
```c
struct sbiret sbi_exit_enclave(unsigned long retval);
```

#### 参数
- `retval`: 返回值

#### 返回值
- 此函数不会返回到飞地，控制权转移到Host

#### 使用示例
```c
// 在飞地代码中
void enclave_exit(long retval) {
    sbi_ecall(SBI_EXT_PENGLAI_ENCLAVE, SBI_EXIT_ENCLAVE,
              retval, 0, 0, 0, 0, 0);
    // 不会执行到这里
}
```

### SBI_ENCLAVE_OCALL (98)

飞地发起OCALL调用Host函数。

#### 函数原型
```c
struct sbiret sbi_enclave_ocall(unsigned long func_id,
                                unsigned long arg0,
                                unsigned long arg1);
```

#### 参数
- `func_id`: OCALL函数ID
- `arg0`: 第一个参数
- `arg1`: 第二个参数

#### 返回值
- OCALL完成后，控制权返回到飞地
- 返回值通过寄存器传递

#### OCALL函数ID
```c
#define OCALL_SYS_WRITE      3   // 系统写操作
#define OCALL_USER_DEFINED   9   // 用户定义的OCALL
```

#### 使用示例
```c
// 在飞地代码中发起OCALL
long ocall_write(const char *buf, size_t len) {
    return sbi_ecall(SBI_EXT_PENGLAI_ENCLAVE, SBI_ENCLAVE_OCALL,
                     OCALL_SYS_WRITE, (unsigned long)buf, len,
                     0, 0, 0).value;
}
```

### SBI_GET_KEY (88)

获取飞地专用的派生密钥。

#### 函数原型
```c
struct sbiret sbi_get_key(unsigned long salt_ptr,
                          unsigned long salt_len,
                          unsigned long key_buf_ptr,
                          unsigned long key_buf_len);
```

#### 参数
- `salt_ptr`: 盐值的虚拟地址
- `salt_len`: 盐值长度
- `key_buf_ptr`: 密钥缓冲区的虚拟地址
- `key_buf_len`: 密钥缓冲区长度

#### 返回值
- `sbiret.error`: 错误码
- `sbiret.value`: 实际生成的密钥长度

#### 使用示例
```c
// 在飞地代码中获取密钥
unsigned char salt[16] = "enclave_salt_123";
unsigned char key[32];

struct sbiret ret = sbi_ecall(SBI_EXT_PENGLAI_ENCLAVE, SBI_GET_KEY,
                              (unsigned long)salt, sizeof(salt),
                              (unsigned long)key, sizeof(key),
                              0, 0);
if (ret.error) {
    // 密钥获取失败
    return ret.error;
}

// 使用生成的密钥
use_derived_key(key, ret.value);
```

## 错误码定义

### 通用错误码
```c
#define ENCLAVE_SUCCESS          0   // 成功
#define ENCLAVE_ERROR           -1   // 一般错误
#define ENCLAVE_NO_MEMORY       -2   // 内存不足
#define RETRY_SPIN_LOCK         -3   // 自旋锁重试
```

### 特殊返回码
```c
#define ENCLAVE_TIMER_IRQ        1   // 定时器中断
#define ENCLAVE_OCALL            2   // OCALL调用
```

### 恢复原因码
```c
#define RESUME_FROM_SYSCALL         1      // 从系统调用恢复
#define RESUME_FROM_TIMER_IRQ    2000      // 从定时器中断恢复
#define RESUME_FROM_MALLOC_PAGES 2001      // 从内存分配恢复
#define RESUME_FROM_FREE_PAGES   2002      // 从内存释放恢复
#define RESUME_FROM_STOP         2003      // 从停止状态恢复
#define RESUME_FROM_OCALL           2      // 从OCALL恢复
```

## 使用最佳实践

### 错误处理
```c
static int handle_sbi_error(struct sbiret ret, const char *op) {
    switch (ret.error) {
        case ENCLAVE_SUCCESS:
            return 0;
        case ENCLAVE_ERROR:
            printk("SBI %s failed: general error\n", op);
            return -EIO;
        case ENCLAVE_NO_MEMORY:
            printk("SBI %s failed: no memory\n", op);
            return -ENOMEM;
        case RETRY_SPIN_LOCK:
            printk("SBI %s failed: retry needed\n", op);
            return -EAGAIN;
        default:
            printk("SBI %s failed: unknown error %ld\n", op, ret.error);
            return -EINVAL;
    }
}
```

### 重试机制
```c
static int sbi_call_with_retry(unsigned long func_id, unsigned long arg0) {
    struct sbiret ret;
    int retry_count = 0;
    
    do {
        ret = sbi_ecall(SBI_EXT_PENGLAI_HOST, func_id, arg0, 0, 0, 0, 0, 0);
        
        if (ret.error != RETRY_SPIN_LOCK) {
            break;
        }
        
        if (++retry_count >= MAX_RETRY_TIMES) {
            break;
        }
        
        usleep_range(100, 200);
    } while (1);
    
    return handle_sbi_error(ret, "retry_call");
}
```

### 参数验证
```c
static int validate_sbi_params(unsigned long arg0, unsigned long arg1) {
    // 检查地址对齐
    if (!IS_ALIGNED(arg0, PAGE_SIZE)) {
        return -EINVAL;
    }
    
    // 检查地址范围
    if (!pfn_valid(__pa(arg0) >> PAGE_SHIFT)) {
        return -EINVAL;
    }
    
    // 检查大小限制
    if (arg1 > MAX_ENCLAVE_SIZE) {
        return -EINVAL;
    }
    
    return 0;
}
```

# 飞地接口使用指南

本文档详细介绍Penglai-PMP中各种接口的使用方法，包括创建、管理和控制飞地的完整API。

## 接口层次结构

### 三层接口架构

```
┌─────────────────────────────────────────────────────────────┐
│                    用户态API (Host API)                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │  飞地管理   │  │  内存管理   │  │      认证API        │  │
│  │    API     │  │    API     │  │                     │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────┬───────────────────────────────────────────────┘
              │ ioctl() 系统调用
              ▼
┌─────────────────────────────────────────────────────────────┐
│                  内核驱动API (Driver API)                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │  IOCTL处理  │  │  内存映射   │  │     SBI调用         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────┬───────────────────────────────────────────────┘
              │ SBI ECall
              ▼
┌─────────────────────────────────────────────────────────────┐
│                   安全监控器API (SM API)                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │  飞地生命   │  │  PMP管理    │  │     上下文管理      │  │
│  │    周期     │  │             │  │                     │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 用户态API详解

### 1. 设备文件操作

#### 1.1 打开设备

```c
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>

// 打开Penglai设备文件
int open_enclave_device(void)
{
    int fd = open("/dev/penglai_enclave_dev", O_RDWR);
    if (fd < 0) {
        perror("Failed to open enclave device");
        return -1;
    }
    return fd;
}

// 关闭设备文件
void close_enclave_device(int fd)
{
    if (fd >= 0) {
        close(fd);
    }
}
```

#### 1.2 IOCTL命令定义

```c
// IOCTL命令定义
#define PENGLAI_ENCLAVE_IOC_MAGIC  0xa4

#define PENGLAI_ENCLAVE_IOC_CREATE_ENCLAVE \
    _IOR(PENGLAI_ENCLAVE_IOC_MAGIC, 0x00, struct penglai_enclave_user_param)

#define PENGLAI_ENCLAVE_IOC_RUN_ENCLAVE \
    _IOR(PENGLAI_ENCLAVE_IOC_MAGIC, 0x01, struct penglai_enclave_user_param)

#define PENGLAI_ENCLAVE_IOC_ATTEST_ENCLAVE \
    _IOR(PENGLAI_ENCLAVE_IOC_MAGIC, 0x02, struct penglai_enclave_ioctl_attest_enclave)

#define PENGLAI_ENCLAVE_IOC_STOP_ENCLAVE \
    _IOR(PENGLAI_ENCLAVE_IOC_MAGIC, 0x03, struct penglai_enclave_user_param)

#define PENGLAI_ENCLAVE_IOC_RESUME_ENCLAVE \
    _IOR(PENGLAI_ENCLAVE_IOC_MAGIC, 0x04, struct penglai_enclave_user_param)

#define PENGLAI_ENCLAVE_IOC_DESTROY_ENCLAVE \
    _IOW(PENGLAI_ENCLAVE_IOC_MAGIC, 0x05, struct penglai_enclave_user_param)

#define PENGLAI_ENCLAVE_MEMORY_RECLAIM \
    _IOW(PENGLAI_ENCLAVE_IOC_MAGIC, 0x07, struct penglai_enclave_user_param)
```

### 2. 飞地创建接口

#### 2.1 参数结构定义

```c
struct penglai_enclave_user_param {
    unsigned long eid;              // 飞地ID (输出参数)
    unsigned long elf_ptr;          // 飞地ELF二进制数据指针
    long elf_size;                  // ELF文件大小 (字节)
    long stack_size;                // 飞地栈大小 (字节)
    unsigned long untrusted_mem_ptr; // 非信任内存指针 (输出参数)
    long untrusted_mem_size;        // 非信任内存大小 (字节)
    long ocall_buf_size;            // OCALL缓冲区大小 (字节)
    int resume_type;                // 恢复类型
};

// 大小限制
#define MAX_ELF_SIZE           (1024 * 1024)     // 1MB
#define MAX_STACK_SIZE         (1024 * 1024)     // 1MB  
#define MAX_UNTRUSTED_MEM_SIZE (16 * 1024 * 1024) // 16MB
```

#### 2.2 创建接口实现

```c
/**
 * 创建新的飞地
 * @param fd: 设备文件描述符
 * @param elf_data: ELF二进制数据
 * @param elf_size: ELF数据大小
 * @param stack_size: 栈大小
 * @param untrusted_size: 非信任内存大小
 * @param ocall_buf_size: OCALL缓冲区大小
 * @param eid: 输出的飞地ID
 * @param untrusted_ptr: 输出的非信任内存指针
 * @return: 0成功，负数失败
 */
int create_enclave(int fd, 
                  void* elf_data, 
                  size_t elf_size,
                  size_t stack_size,
                  size_t untrusted_size,
                  size_t ocall_buf_size,
                  unsigned long* eid,
                  void** untrusted_ptr)
{
    struct penglai_enclave_user_param param = {0};
    int ret;
    
    // 1. 验证参数
    if (!elf_data || !eid || !untrusted_ptr) {
        errno = EINVAL;
        return -1;
    }
    
    if (elf_size > MAX_ELF_SIZE || 
        stack_size > MAX_STACK_SIZE || 
        untrusted_size > MAX_UNTRUSTED_MEM_SIZE) {
        errno = EINVAL;
        return -1;
    }
    
    // 2. 设置参数
    param.elf_ptr = (unsigned long)elf_data;
    param.elf_size = elf_size;
    param.stack_size = stack_size;
    param.untrusted_mem_size = untrusted_size;
    param.ocall_buf_size = ocall_buf_size;
    
    // 3. 调用IOCTL
    ret = ioctl(fd, PENGLAI_ENCLAVE_IOC_CREATE_ENCLAVE, &param);
    if (ret < 0) {
        perror("Failed to create enclave");
        return ret;
    }
    
    // 4. 返回结果
    *eid = param.eid;
    *untrusted_ptr = (void*)param.untrusted_mem_ptr;
    
    printf("Enclave created successfully:\n");
    printf("  EID: %lu\n", *eid);
    printf("  Untrusted memory: %p\n", *untrusted_ptr);
    
    return 0;
}
```

#### 2.3 使用示例

```c
#include <stdio.h>
#include <stdlib.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>

int main()
{
    int fd, ret;
    unsigned long eid;
    void* untrusted_ptr;
    void* elf_data;
    size_t elf_size;
    
    // 1. 打开设备文件
    fd = open_enclave_device();
    if (fd < 0) return -1;
    
    // 2. 加载ELF文件
    ret = load_elf_file("enclave.elf", &elf_data, &elf_size);
    if (ret < 0) {
        close_enclave_device(fd);
        return -1;
    }
    
    // 3. 创建飞地
    ret = create_enclave(fd, elf_data, elf_size,
                        64 * 1024,    // 64KB stack
                        1024 * 1024,  // 1MB untrusted memory
                        4 * 1024,     // 4KB OCALL buffer
                        &eid, &untrusted_ptr);
    
    if (ret < 0) {
        printf("Failed to create enclave: %d\n", ret);
        goto cleanup;
    }
    
    printf("Enclave created with EID: %lu\n", eid);
    
cleanup:
    free(elf_data);
    close_enclave_device(fd);
    return ret;
}
```

### 3. 飞地运行控制接口

#### 3.1 运行飞地

```c
/**
 * 运行飞地
 * @param fd: 设备文件描述符
 * @param eid: 飞地ID
 * @return: 运行结果
 */
int run_enclave(int fd, unsigned long eid)
{
    struct penglai_enclave_user_param param = {0};
    int ret;
    
    param.eid = eid;
    param.resume_type = 0;  // 首次运行
    
    ret = ioctl(fd, PENGLAI_ENCLAVE_IOC_RUN_ENCLAVE, &param);
    
    switch (ret) {
    case 0:
        printf("Enclave %lu executed successfully\n", eid);
        break;
    case 1:
        printf("Enclave %lu interrupted by timer\n", eid);
        break;
    case 2:
        printf("Enclave %lu made OCALL\n", eid);
        break;
    default:
        printf("Enclave %lu execution failed: %d\n", eid, ret);
        break;
    }
    
    return ret;
}
```

#### 3.2 停止飞地

```c
/**
 * 停止飞地
 * @param fd: 设备文件描述符
 * @param eid: 飞地ID
 * @return: 0成功，负数失败
 */
int stop_enclave(int fd, unsigned long eid)
{
    struct penglai_enclave_user_param param = {0};
    int ret;
    
    param.eid = eid;
    
    ret = ioctl(fd, PENGLAI_ENCLAVE_IOC_STOP_ENCLAVE, &param);
    if (ret < 0) {
        perror("Failed to stop enclave");
        return ret;
    }
    
    printf("Enclave %lu stopped successfully\n", eid);
    return 0;
}
```

#### 3.3 恢复飞地

```c
// 恢复类型定义
#define RESUME_FROM_TIMER_IRQ    1
#define RESUME_FROM_STOP         2  
#define RESUME_FROM_OCALL        3
#define USER_PARAM_RESUME_FROM_CUSTOM_OCALL 1000

/**
 * 恢复飞地执行
 * @param fd: 设备文件描述符
 * @param eid: 飞地ID
 * @param resume_type: 恢复类型
 * @return: 0成功，负数失败
 */
int resume_enclave(int fd, unsigned long eid, int resume_type)
{
    struct penglai_enclave_user_param param = {0};
    int ret;
    
    param.eid = eid;
    param.resume_type = resume_type;
    
    ret = ioctl(fd, PENGLAI_ENCLAVE_IOC_RESUME_ENCLAVE, &param);
    if (ret < 0) {
        perror("Failed to resume enclave");
        return ret;
    }
    
    printf("Enclave %lu resumed with type %d\n", eid, resume_type);
    return ret;
}
```

#### 3.4 销毁飞地

```c
/**
 * 销毁飞地并释放资源
 * @param fd: 设备文件描述符
 * @param eid: 飞地ID
 * @return: 0成功，负数失败
 */
int destroy_enclave(int fd, unsigned long eid)
{
    struct penglai_enclave_user_param param = {0};
    int ret;
    
    param.eid = eid;
    
    ret = ioctl(fd, PENGLAI_ENCLAVE_IOC_DESTROY_ENCLAVE, &param);
    if (ret < 0) {
        perror("Failed to destroy enclave");
        return ret;
    }
    
    printf("Enclave %lu destroyed successfully\n", eid);
    return 0;
}
```

### 4. 飞地认证接口

#### 4.1 认证参数结构

```c
struct penglai_enclave_ioctl_attest_enclave {
    unsigned long eid;          // 飞地ID
    unsigned long report_ptr;   // 认证报告输出缓冲区
    unsigned long nonce;        // 随机数
};

// 认证报告结构
struct enclave_report {
    unsigned char hash[32];     // 飞地度量值 (SHA-256)
    unsigned char signature[64]; // 签名
    unsigned long nonce;        // 随机数
    unsigned long timestamp;    // 时间戳
};
```

#### 4.2 认证接口实现

```c
/**
 * 生成飞地认证报告
 * @param fd: 设备文件描述符
 * @param eid: 飞地ID
 * @param nonce: 随机数
 * @param report: 输出认证报告
 * @return: 0成功，负数失败
 */
int attest_enclave(int fd, 
                  unsigned long eid, 
                  unsigned long nonce,
                  struct enclave_report* report)
{
    struct penglai_enclave_ioctl_attest_enclave param = {0};
    int ret;
    
    if (!report) {
        errno = EINVAL;
        return -1;
    }
    
    param.eid = eid;
    param.nonce = nonce;
    param.report_ptr = (unsigned long)report;
    
    ret = ioctl(fd, PENGLAI_ENCLAVE_IOC_ATTEST_ENCLAVE, &param);
    if (ret < 0) {
        perror("Failed to attest enclave");
        return ret;
    }
    
    printf("Attestation report generated for enclave %lu\n", eid);
    return 0;
}
```

### 5. 内存管理接口

#### 5.1 内存回收

```c
/**
 * 回收飞地内存
 * @param fd: 设备文件描述符
 * @param eid: 飞地ID
 * @return: 0成功，负数失败
 */
int reclaim_enclave_memory(int fd, unsigned long eid)
{
    struct penglai_enclave_user_param param = {0};
    int ret;
    
    param.eid = eid;
    
    ret = ioctl(fd, PENGLAI_ENCLAVE_MEMORY_RECLAIM, &param);
    if (ret < 0) {
        perror("Failed to reclaim enclave memory");
        return ret;
    }
    
    printf("Memory reclaimed for enclave %lu\n", eid);
    return 0;
}
```

## 高级用法和最佳实践

### 1. OCALL机制处理

```c
/**
 * 处理飞地OCALL
 * @param fd: 设备文件描述符
 * @param eid: 飞地ID
 * @param untrusted_ptr: 非信任内存区域
 * @return: 处理结果
 */
int handle_enclave_ocall(int fd, unsigned long eid, void* untrusted_ptr)
{
    // 从非信任内存读取OCALL参数
    unsigned long* ocall_func_id = (unsigned long*)untrusted_ptr;
    unsigned long* ocall_arg0 = ocall_func_id + 1;
    unsigned long* ocall_arg1 = ocall_func_id + 2;
    
    printf("OCALL Function ID: %lu\n", *ocall_func_id);
    printf("OCALL Arg0: %lu\n", *ocall_arg0);
    printf("OCALL Arg1: %lu\n", *ocall_arg1);
    
    // 根据函数ID处理OCALL
    switch (*ocall_func_id) {
    case 1: // 打印字符串
        printf("Enclave says: %s\n", (char*)*ocall_arg0);
        break;
    case 2: // 获取时间
        *ocall_arg0 = time(NULL);
        break;
    default:
        printf("Unknown OCALL function: %lu\n", *ocall_func_id);
        return -1;
    }
    
    // 恢复飞地执行
    return resume_enclave(fd, eid, RESUME_FROM_OCALL);
}
```

### 2. 完整的飞地生命周期管理

```c
/**
 * 完整的飞地使用示例
 */
int enclave_complete_example(const char* elf_file)
{
    int fd, ret = 0;
    unsigned long eid;
    void* untrusted_ptr;
    void* elf_data;
    size_t elf_size;
    struct enclave_report report;
    
    // 1. 初始化
    fd = open_enclave_device();
    if (fd < 0) return -1;
    
    // 2. 加载ELF文件
    if (load_elf_file(elf_file, &elf_data, &elf_size) < 0) {
        ret = -1;
        goto cleanup;
    }
    
    // 3. 创建飞地
    if (create_enclave(fd, elf_data, elf_size, 
                      64 * 1024, 1024 * 1024, 4 * 1024,
                      &eid, &untrusted_ptr) < 0) {
        ret = -1;
        goto cleanup;
    }
    
    // 4. 生成认证报告
    if (attest_enclave(fd, eid, 0x12345678, &report) < 0) {
        ret = -1;
        goto destroy;
    }
    
    // 5. 运行飞地
    int run_result;
    while ((run_result = run_enclave(fd, eid)) > 0) {
        switch (run_result) {
        case 1: // 定时器中断
            printf("Enclave interrupted by timer, resuming...\n");
            resume_enclave(fd, eid, RESUME_FROM_TIMER_IRQ);
            break;
        case 2: // OCALL
            printf("Handling enclave OCALL...\n");
            handle_enclave_ocall(fd, eid, untrusted_ptr);
            break;
        }
    }
    
destroy:
    // 6. 销毁飞地
    destroy_enclave(fd, eid);
    
cleanup:
    // 7. 清理资源
    if (elf_data) free(elf_data);
    close_enclave_device(fd);
    
    return ret;
}
```

### 3. 错误处理和调试

```c
/**
 * 错误代码定义
 */
#define ENCLAVE_SUCCESS                 0
#define ENCLAVE_ERROR                  -1
#define ENCLAVE_NO_MEMORY              -2
#define ENCLAVE_INVALID_PARAM          -3
#define ENCLAVE_INVALID_ELF            -4
#define ENCLAVE_NOT_FOUND              -5
#define ENCLAVE_STATE_ERROR            -6

/**
 * 获取错误描述
 */
const char* get_enclave_error_string(int error_code)
{
    switch (error_code) {
    case ENCLAVE_SUCCESS:
        return "Success";
    case ENCLAVE_ERROR:
        return "General error";
    case ENCLAVE_NO_MEMORY:
        return "Out of memory";
    case ENCLAVE_INVALID_PARAM:
        return "Invalid parameter";
    case ENCLAVE_INVALID_ELF:
        return "Invalid ELF file";
    case ENCLAVE_NOT_FOUND:
        return "Enclave not found";
    case ENCLAVE_STATE_ERROR:
        return "Invalid enclave state";
    default:
        return "Unknown error";
    }
}

/**
 * 错误处理宏
 */
#define CHECK_RESULT(op, msg) do { \
    int __ret = (op); \
    if (__ret < 0) { \
        fprintf(stderr, "%s failed: %s (%d)\n", \
                (msg), get_enclave_error_string(__ret), __ret); \
        return __ret; \
    } \
} while(0)
```

## SDK库接口

### 高级SDK封装

```c
// 飞地句柄结构
struct enclave_handle {
    int fd;                     // 设备文件描述符
    unsigned long eid;          // 飞地ID
    void* untrusted_ptr;        // 非信任内存指针
    size_t untrusted_size;      // 非信任内存大小
    int state;                  // 飞地状态
};

/**
 * 初始化飞地句柄
 */
struct enclave_handle* penglai_enclave_init(const char* elf_file, 
                                           size_t stack_size,
                                           size_t untrusted_size)
{
    struct enclave_handle* handle = malloc(sizeof(struct enclave_handle));
    if (!handle) return NULL;
    
    // 实现初始化逻辑...
    
    return handle;
}

/**
 * 清理飞地句柄
 */
void penglai_enclave_cleanup(struct enclave_handle* handle)
{
    if (handle) {
        if (handle->state != ENCLAVE_STATE_DESTROYED) {
            destroy_enclave(handle->fd, handle->eid);
        }
        close_enclave_device(handle->fd);
        free(handle);
    }
}
```

这个接口文档提供了Penglai-PMP中飞地管理的完整API参考，包括基础操作、高级用法和最佳实践。

# Penglai opensbi扩展API

### 介绍

本文档描述了PENGLAI飞地使用的Opensbi接口。它包含两部分：一部分是由主机内核调用的（主机端SBI扩展）；另一部分是由飞地调用的（飞地端SBI扩展）。

### 用于Penglai飞地的主机端SBI扩展

+ **扩展ID: 0x100100**

+ **Penglai飞地的通用接口：**

  通用接口必须在Penglai监控器中实现。

  | 宏                  | 功能ID | 参数                                                |
  | ------------------- | ------ | -------------------------------------------------- |
  | SBI_CREATE_ENCLAVE  | 99     | **arg0**: 飞地创建参数                              |
  | SBI_ATTEST_ENCLAVE  | 98     | **arg0**: eid<br />**arg1**: 返回的飞地度量报告<br />**arg2**: 随机数 |
  | SBI_RUN_ENCLAVE     | 97     | **arg0**: eid<br />**arg1**: 飞地运行参数           |
  | SBI_STOP_ENCLAVE    | 96     | **arg0**: eid                                       |
  | SBI_RESUME_ENCLAVE  | 95     | **arg0**: eid<br />**arg1**: resume_func_id        |
  | SBI_DESTROY_ENCLAVE | 94     | **arg0**: eid                                       |

+ **函数**

  **SBI_CREATE_ENCLAVE （FID #99）**

  ```c
  typedef struct enclave_create_param
  {
    unsigned int *eid_ptr;
    char name[NAME_LEN];
    enclave_type_t type;
  
    unsigned long paddr;
    unsigned long size;
  
    unsigned long entry_point;
  
    unsigned long free_mem;
  
    //飞地与内核共享的内存
    unsigned long kbuffer;//paddr
    unsigned long kbuffer_size;
  
    //飞地与主机共享的内存
    unsigned long shm_paddr;
    unsigned long shm_size;
  
    unsigned long *ecall_arg0;
    unsigned long *ecall_arg1;
    unsigned long *ecall_arg2;
    unsigned long *ecall_arg3;
    unsigned long *retval;
    //扩展参数
    //...
  }
  
  // enclave_create_param->a0
  uintptr_t sbi_create_enclave(struct enclave_create_param *enclave_create_param)
  ```

  使用给定参数创建飞地，监控器将初始化飞地元数据，但不会运行此飞地。

  + 参数:
    + enclave_create_param: 飞地创建参数的结构体。

  **SBI_ATTEST_ENCLAVE （FID #98）**

  获取具有给定随机数和eid的证明报告。用户可以稍后验证证明报告。

  ```c
  struct sm_report_t
  {
    unsigned char hash[HASH_SIZE];
    unsigned char signature[SIGNATURE_SIZE];
    unsigned char sm_pub_key[PUBLIC_KEY_SIZE];
  };
  
  struct enclave_report_t
  {
    unsigned char hash[HASH_SIZE];
    unsigned char signature[SIGNATURE_SIZE];
    uintptr_t nonce;
  };
  
  struct report_t
  {
    struct sm_report_t sm;
    struct enclave_report_t enclave;
    unsigned char dev_pub_key[PUBLIC_KEY_SIZE];
  };
  
  // eid->a0, report->a1, nonce->a2
  uintptr_t sbi_attest_enclave(unsigned long eid, struct report_t *report, unsigned long nonce);
  ```

  + 参数:
    + eid: 被证明的飞地id
    + report: 证明报告的结构体指针，主机在证明后将接收此报告。
    + nonce: 证明随机数

  **SBI_RUN_ENCLAVE （FID #97）**

  运行已创建的飞地。监控器将保留主机的运行上下文（寄存器和ocall处理程序等），并切换到飞地模式。

  ```c
    struct enclave_run_param
    {
      //零拷贝内存范围，可选！
      unsigned long mm_arg_addr;
      unsigned long mm_arg_size;
      //扩展参数
      //...
    } ;
    
    // eid->a0, enclave_run_arg->a1
    uintptr_t sbi_run_enclave(unsigned long eid, struct enclave_run_param * enclave_run_arg);
  ```

  + 参数:
    + eid: 给定飞地id
    + enclave_run_args: 飞地运行参数的结构体

  **SBI_STOP_ENCLAVE （FID #96）**

  主机内核可以强制停止运行中的飞地。已停止的飞地可以稍后恢复，因此监控器需要保存飞地上下文，不能释放飞地资源。DoS攻击不在讨论范围内。

  ```c
    // eid->a0
    uintptr_t sbi_stop_enclave(unsigned long eid);
  ```

  + 参数:
    + eid: 给定飞地id 

  **SBI_RESUME_ENCLAVE （FID #95）**

  重新运行飞地。飞地可以被停止或被调度出去（例如，调用ocall函数）。然而，主机可以使用此函数使用之前的上下文恢复飞地。

  ```c
  #define RESUME_FROM_TIMER_IRQ    0
  #define RESUME_FROM_STOP         1
  #define RESUME_FROM_OCALL        2  
  
  // eid->a0, resume_func_id->a1
    uintptr_t sbi_resume_enclave(unsigned long eid, unsigned long resume_func_id);
  ```

  + 参数:
    + eid: 给定飞地id
    + resume_func_id: 已停止飞地的恢复原因
      + RESUME_FROM_TIMER_IRQ  0 
      + RESUME_FROM_STOP            1
      + RESUME_FROM_OCALL          2  

  **SBI_DESTROY_ENCLAVE （FID #94）**

  主机可以销毁飞地（例如，终止主机程序也将终止相应的飞地）。监控器将清除所有飞地元数据并释放其资源。DoS攻击不在讨论范围内。

  ```c
    // eid->a0
    uintptr_t sbi_destroy_enclave(unsigned long eid)
  ```

  + 参数
    + eid: 给定飞地id。

  

+ **SBI返回值：**

  + sbi_error:

    | `a0`                                | 错误号 | 描述                       |
    | ----------------------------------- | ------ | -------------------------- |
    | SBI_ENCLAVE_UNDEFINED_ERROR         | -1     | 飞地未定义的错误          |
    | SBI_ENCLAVE_NO_MEM                  | -2     | 监控器没有内存创建飞地    |
    | SBI_ENCLAVE_NOT_EXISTED             | -3     | 飞地不存在                |
    | SBI_ENCLAVE_ALREADY_EXISTED         | -4     | 飞地已经存在              |
    | SBI_ENCLAVE_ALLOC_FAILED            | -5     | 分配飞地失败              |
    | SBI_ENCLAVE_ARG_ERROR               | -6     | 参数错误                  |
    | SBI_ENCLAVE_ATTESTATION_FAILED      | -7     | 飞地证明失败              |
    | SBI_ENCLAVE_SECURITY_CHECK_FAILED   | -8     | 飞地安全检查失败          |
    | SBI_ENCLAVE_IPI_NOTIFICATION_FAILED | -9     | 飞地ipi通知失败           |
    
  + sbi return val:

    | `a1`             | 值   |
    | ---------------- | ---- |
    | ENCLAVE_SUCCESS  | 0    |
    | ENCLAVE_OCALL    | 1    |
    | ENCLAVE_TIME_IRQ | 2    |


### 用于Penglai飞地的飞地端SBI扩展

+ **S+U飞地**

  + 扩展ID: 0x100101

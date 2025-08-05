API参考
=======

该API参考手册为Penglai SDK提供了全面的指南，详细介绍了开发安全飞地应用程序的所有公共接口。API根据功能和使用位置（主机或飞地）进行组织。

主机端API
---------

这些API由主机应用程序用于管理飞地的生命周期。

核心数据结构
^^^^^^^^^^^^

.. code-block:: c

   struct PLenclave {
     struct elf_args *elffile;
     int eid;                    // 飞地ID
     int fd;                     // 设备文件描述符
     struct penglai_enclave_user_param user_param;
     struct penglai_enclave_attest_param attest_param;
   };

飞地管理函数
^^^^^^^^^^^^

.. list-table:: 飞地管理API
   :header-rows: 1
   :widths: 25 25 35 15

   * - 函数
     - 描述
     - 参数
     - 返回值
   * - ``PLenclave_init``
     - 初始化飞地结构
     - ``PLenclave*``: 指向飞地结构的指针
     - void
   * - ``PLenclave_finalize``
     - 清理飞地结构
     - ``PLenclave*``: 指向飞地结构的指针
     - void
   * - ``PLenclave_create``
     - 创建新飞地
     - ``PLenclave*``: 飞地结构，``elf_args*``: ELF二进制文件，``enclave_args*``: 飞地参数
     - int: 成功时为0
   * - ``PLenclave_run``
     - 执行飞地
     - ``PLenclave*``: 要运行的飞地
     - int: 来自飞地的返回值
   * - ``PLenclave_stop``
     - 停止运行中的飞地
     - ``PLenclave*``: 要停止的飞地
     - int: 成功时为0
   * - ``PLenclave_resume``
     - 恢复已停止的飞地
     - ``PLenclave*``: 要恢复的飞地
     - int: 成功时为0
   * - ``PLenclave_destroy``
     - 销毁飞地
     - ``PLenclave*``: 要销毁的飞地
     - int: 成功时为0
   * - ``PLenclave_attest``
     - 生成认证报告
     - ``PLenclave*``: 飞地，``nonce``: 随机nonce
     - int: 成功时为0
   * - ``PLenclave_debug_print``
     - 打印飞地的调试信息
     - ``PLenclave*``: 飞地结构
     - int: 成功时为0

示例：主机应用程序管理飞地
^^^^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: c

   #include "penglai-enclave.h"
    
   int main() {
       struct PLenclave enclave;
       struct elf_args elf_args;
       struct enclave_args params;
       
       // 初始化飞地结构
       PLenclave_init(&enclave);
       
       // 加载飞地二进制文件（实现特定）
       load_elf_enclave(&elf_args, "my_enclave.eapp");
       
       // 设置飞地参数（实现特定）
       params.untrusted_mem_size = 4096; // 1页
       params.untrusted_mem_ptr = (void*)mmap(...);
       
       // 创建飞地
       if (PLenclave_create(&enclave, &elf_args, &params) != 0) {
           printf("飞地创建失败\n");
           return -1;
       }
       
       // 运行飞地
       int ret = PLenclave_run(&enclave);
       
       // 根据应用程序逻辑处理返回值
       
       // 清理
       PLenclave_destroy(&enclave);
       PLenclave_finalize(&enclave);
       
       return 0;
   }

飞地应用程序API
---------------

这些API在飞地应用程序内部使用。

内存布局
^^^^^^^^

.. code-block:: text

   /***********************/  /*0x1000000000 + 2*4096*/
   /*    不信任内存    */
   /***********************/  /*0x1000000000*/
   /*                     */
   /***********************/  /*brk + 16*4096*/
   /*        堆         */
   /***********************/  /*brk*/
   /*      代码与数据    */
   /***********************/  /*0x1000*/

核心函数和宏
^^^^^^^^^^^^

.. list-table:: 飞地内部API
   :header-rows: 1
   :widths: 30 30 25 15

   * - 函数/宏
     - 描述
     - 参数
     - 返回值
   * - ``EAPP_RETURN``
     - 带返回值退出飞地
     - ``rval``: 返回值
     - 不返回
   * - ``get_untrusted_mem_ptr``
     - 获取不信任内存的指针
     - ``args``: 参数数组
     - 不信任内存的地址
   * - ``get_untrusted_mem_size``
     - 获取不信任内存的大小
     - ``args``: 参数数组
     - 不信任内存的大小
   * - ``EAPP_ENTRY``
     - 标记飞地入口点（宏）
     - -
     - -
   * - ``eapp_print``
     - 从飞地打印消息
     - ``s``: 格式字符串，``...``: 可变参数
     - void

示例：简单的飞地应用程序
^^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: c

   #include "eapp.h"
   #include "print.h"
    
   EAPP_ENTRY int main(unsigned long* args) {
       // 获取对不信任内存的访问
       unsigned long untrusted_ptr = get_untrusted_mem_ptr(args);
       unsigned long untrusted_size = get_untrusted_mem_size(args);
       
       // 打印消息
       eapp_print("来自飞地的问候！不信任内存大小：%lu\n", untrusted_size);
       
       // 在此处进行安全处理
       
       // 从飞地返回
       EAPP_RETURN(0);
   }

参考：`eapp.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/eapp.h>`_, [print.h](https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/print.h)

OCALL接口
---------

OCALL（外部调用）允许飞地向主机环境发出请求。这些定义为常量。

OCALL常量
^^^^^^^^^

.. list-table:: OCALL常量表
   :header-rows: 1
   :widths: 30 10 60

   * - 常量
     - 值
     - 描述
   * - ``OCALL_NR_WRITE``
     - 64
     - 写数据
   * - ``OCALL_MEMORY_EXTEND``
     - 2001
     - 请求额外内存
   * - ``OCALL_MEMORY_FREE``
     - 2002
     - 释放先前分配的内存
   * - ``OCALL_SYSCALL``
     - 2003
     - 执行系统调用
   * - ``OCALL_CACHE_BINDING``
     - 2004
     - 绑定缓存
   * - ``OCALL_CACHE_UNBINDING``
     - 2005
     - 解绑缓存
   * - ``OCALL_SYS_WRITE``
     - 3
     - 系统写调用
   * - ``OCALL_USER_DEFINED``
     - 9
     - 用户定义调用
   * - ``OCALL_DERIVE_SEAL_KEY``
     - 10
     - 派生密封密钥

参考：`ocall.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/ocall.h>`_

数据密封API
-----------

数据密封用于将敏感数据安全地存储在飞地外部，确保只能由同一平台上的同一飞地访问。

核心数据结构
^^^^^^^^^^^^

.. code-block:: c

   typedef struct _sealed_data_t {
       uint8_t nonce[SEAL_DATA_NONCE_LEN];
       uint8_t salt[SEAL_KEY_SALT_LEN];
       uint32_t txt_encrypt_size;
       uint32_t add_mac_txt_size;
       uint8_t payload_data[];
   } penglai_sealed_data_t;

数据密封函数
^^^^^^^^^^^^

.. list-table:: 数据密封API
   :header-rows: 1
   :widths: 35 25 30 10

   * - 函数
     - 描述
     - 参数
     - 返回值
   * - ``penglai_calc_sealed_data_size``
     - 计算密封数据所需缓冲区大小
     - ``add_mac_txt_size``: 附加MAC文本长度，``txt_encrypt_size``: 要加密的数据长度
     - 字节数，或错误时为UINT32_MAX
   * - ``penglai_get_add_mac_txt_len``
     - 获取附加MAC文本的长度
     - ``p_sealed_data``: 指向密封数据的指针
     - 字节数，或错误时为UINT32_MAX
   * - ``penglai_get_encrypt_txt_len``
     - 获取加密文本的长度
     - ``p_sealed_data``: 指向密封数据的指针
     - 字节数，或错误时为UINT32_MAX
   * - ``penglai_seal_data``
     - 密封（加密）数据
     - 参见详细API
     - 成功时为0，失败时为-1
   * - ``penglai_unseal_data``
     - 解封（解密）数据
     - 参见详细API
     - 成功时为0，失败时为-1
   * - ``DeriveSealingKey``
     - 派生密封密钥
     - ``salt``: 盐缓冲区，``salt_len``: 盐长度，``seal_key_buf``: 输出密钥缓冲区，``seal_key_len``: 密钥长度
     - 成功时为0

示例：密封和解封数据
^^^^^^^^^^^^^^^^^^^^

.. code-block:: c

   #include "seal.h"
    
   // 要密封的数据
   const uint8_t secret_data[] = "这是敏感数据";
   const uint32_t secret_data_size = sizeof(secret_data) - 1;
    
   // 附加认证数据（可选）
   const uint8_t aad[] = "附加认证数据";
   const uint32_t aad_size = sizeof(aad) - 1;
    
   int seal_example() {
       // 计算密封数据结构所需大小
       uint32_t sealed_size = penglai_calc_sealed_data_size(aad_size, secret_data_size);
       if (sealed_size == UINT32_MAX) return -1;
       
       // 分配密封数据缓冲区
       penglai_sealed_data_t* sealed_data = (penglai_sealed_data_t*)malloc(sealed_size);
       if (!sealed_data) return -1;
       
       // 密封数据
       int ret = penglai_seal_data(
           aad_size, aad,
           secret_data_size, secret_data,
           sealed_size, sealed_data
       );
       
       if (ret != 0) {
           free(sealed_data);
           return -1;
       }
       
       // 根据需要使用sealed_data - 存储等
       
       // 需要时解封数据
       uint8_t* decrypted = (uint8_t*)malloc(secret_data_size);
       uint8_t* retrieved_aad = (uint8_t*)malloc(aad_size);
       uint32_t decrypted_size = secret_data_size;
       uint32_t retrieved_aad_size = aad_size;
       
       ret = penglai_unseal_data(
           sealed_data,
           retrieved_aad, &retrieved_aad_size,
           decrypted, &decrypted_size
       );
       
       if (ret == 0) {
           // 成功解封
           eapp_print("解封数据：%.*s\n", decrypted_size, decrypted);
       }
       
       // 清理
       free(sealed_data);
       free(decrypted);
       free(retrieved_aad);
       
       return ret;
   }

参考：`seal.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/app/include/seal.h>`_

加密API
-------

Penglai SDK提供使用中国国家标准算法的加密服务。

SM4加密API
^^^^^^^^^^

SM4是一种支持CBC（密码块链）和OCB（偏移码本）模式的块加密算法。

.. list-table:: SM4加密API
   :header-rows: 1
   :widths: 20 20 45 15

   * - 函数
     - 描述
     - 参数
     - 返回值
   * - ``SM4_CBC_Encrypt``
     - 使用SM4-CBC加密数据
     - ``Key``: 128位密钥，``IV``: 初始化向量，``PlainText``: 输入数据，``PlainTextLen``: 输入长度，``CipherText``: 输出缓冲区，``CipherTextLen``: 输出缓冲区大小
     - 密文大小（字节）
   * - ``SM4_CBC_Decrypt``
     - 使用SM4-CBC解密数据
     - ``Key``: 128位密钥，``IV``: 初始化向量，``CipherText``: 加密数据，``CipherTextLen``: 输入长度，``PlainText``: 输出缓冲区，``PlainTextLen``: 输出缓冲区大小
     - 明文大小（字节）
   * - ``SM4_OCB_Encrypt``
     - 带认证加密数据
     - ``key``: 128位密钥，``nonce``: 初始化向量，``nonce_length``: Nonce长度，``message``: 输入数据，``message_length``: 输入长度，``associated_data``: 附加认证数据，``associated_data_length``: AAD长度，``out``: 输出缓冲区
     - void
   * - ``SM4_OCB_Decrypt``
     - 解密并认证数据
     - ``key``: 128位密钥，``nonce``: 初始化向量，``nonce_length``: Nonce长度，``encrypted``: 带标签的加密数据，``encrypted_length``: 加密数据长度，``associated_data``: 附加认证数据，``associated_data_length``: AAD长度，``out``: 输出缓冲区
     - 成功时为0

示例：SM4-OCB加密和解密
^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: c

   #include "SM4_Enc.h"
    
   int sm4_example() {
       // 密钥和nonce
       unsigned char key[16] = {0x01, 0x23, 0x45, 0x67, 0x89, 0xAB, 0xCD, 0xEF, 
                                0xFE, 0xDC, 0xBA, 0x98, 0x76, 0x54, 0x32, 0x10};
       unsigned char nonce[16] = {0};
       
       // 要加密的数据
       const char* message = "安全消息";
       unsigned int message_length = strlen(message);
       
       // 附加认证数据（可选）
       const char* aad = "头部数据";
       unsigned int aad_length = strlen(aad);
       
       // 分配加密数据+标签缓冲区
       unsigned char* encrypted = malloc(message_length + OCB_TAG_SIZE);
       
       // 加密
       SM4_OCB_Encrypt(key, nonce, sizeof(nonce), 
                       (unsigned char*)message, message_length,
                       (unsigned char*)aad, aad_length,
                       encrypted);
       
       // 分配解密数据缓冲区
       unsigned char* decrypted = malloc(message_length);
       
       // 解密并验证
       int result = SM4_OCB_Decrypt(key, nonce, sizeof(nonce),
                                   encrypted, message_length,
                                   (unsigned char*)aad, aad_length,
                                   decrypted);
       
       if (result == 0) {
           // 认证成功
           printf("解密：%.*s\n", message_length, decrypted);
       } else {
           // 认证失败
           printf("认证失败！\n");
       }
       
       free(encrypted);
       free(decrypted);
       
       return result;
   }

其他加密API
^^^^^^^^^^^

Penglai SDK还提供了以下算法的实现：

- **SM2**：椭圆曲线加密（数字签名和密钥交换）
- **SM3**：加密哈希函数
- **随机数生成**

有关这些算法的详细API信息，请参考 ``lib/gm/include`` 目录中的头文件。

参考：`SM4_Enc.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/gm/include/SM4_Enc.h>`_

其他资源
--------

有关使用这些API的实用示例，请参考SDK的 ``demo/`` 目录中的演示应用程序，这些示例展示了从简单的"hello world"示例到更复杂的加密操作的各种用例。

.. mermaid::

   graph TD
       A[主机应用程序] -->|PLenclave_create| B[飞地]
       A -->|PLenclave_run| B
       A -->|PLenclave_stop| B
       A -->|PLenclave_resume| B
       A -->|PLenclave_destroy| B
       B -->|EAPP_RETURN| A
       B -->|OCALL| A
       A -->|PLenclave_attest| C[认证报告]
       B -->|eapp_print| D[调试输出]
       B -->|penglai_seal_data| E[密封数据]
       B -->|penglai_unseal_data| F[解密数据]
       B -->|SM4_OCB_Encrypt| G[加密数据]
       B -->|SM4_OCB_Decrypt| G

上图展示了Penglai SDK中主要API组件之间的关系，显示了主机和飞地组件如何交互以及数据如何通过系统流动。

验证机制
========

远程证明是可信执行环境（TEE）如蓬莱飞地（Penglai Enclave）中的一个关键安全特性。它允许远程方验证他们正在与一个真实、未修改的飞地进行通信，该飞地运行在受信任的硬件上。在本指南中，我们将探讨蓬莱如何实现证明机制、它们的工作原理以及如何在您的应用程序中使用它们。

蓬莱中的证明遵循以下基本步骤：

1. **飞地测量**：对飞地的代码、数据和配置进行加密测量
2. **签名**：对这一测量进行加密签名
3. **验证**：允许远程方验证签名并信任飞地

蓬莱的证明基于中国加密标准：

- SM2用于非对称加密（类似于ECDSA）
- SM3用于哈希（类似于SHA-256）

证明架构
--------

蓬莱中的证明系统由三个主要组件组成：

.. mermaid::

   flowchart TB
       subgraph 开发时
           A[签名工具] -->|签名飞地| B[已签名的飞地]
       end

       subgraph 运行时
           C[验证服务] -->|验证| D[宿主应用程序]
           D -->|加载| E[飞地]
           D -->|请求证明| E
           E -->|返回引言| D
       end

       B --> D

1. **签名工具**：在开发过程中测量和签名飞地的实用工具
2. **运行时证明**：用于请求和生成证明报告的API
3. **验证机制**：用于验证证明报告的逻辑

飞地签名过程
------------

在飞地可以部署之前，它必须被签名。签名过程测量飞地并在飞地与其作者之间创建加密绑定。

飞地签名工作原理
^^^^^^^^^^^^^^^^

1. **测量生成**：签名工具计算飞地的加密哈希：

   - 代码段（来自ELF文件）
   - 数据段（初始化数据）
   - 堆栈配置
   - 堆配置

   使用SM3哈希算法创建飞地的唯一指纹：

   .. code-block:: c

      static void SHA_SM3_hash(unsigned char *data, int len, unsigned char *hash) {
        SM3_init(&hash_ctx);
        SM3_update(&hash_ctx, data, len);
        SM3_done(&hash_ctx, hash);
      }

   参考：`attest.c测量生成 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/attest.c#L102-L129>`_

2. **签名生成**：使用SM2签名算法对哈希进行签名：

   .. code-block:: c

      SM2_Sign((unsigned char *)hash, HASH_SIZE, (unsigned char *)(private_key->d),
               (unsigned char *)(signature->r),
               (unsigned char *)(signature->s));

   参考：`attest.c签名生成 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/attest.c#L131-L136>`_

3. **元数据创建**：将签名、测量（哈希）和公钥嵌入飞地二进制文件中：

   .. code-block:: c

      typedef struct _enclave_css_t {        /* 160字节 */
          unsigned char enclave_hash[HASH_SIZE];          /* (32) */
          unsigned char signature[SIGNATURE_SIZE];        /* (64) */
          unsigned char user_pub_key[PUBLIC_KEY_SIZE];    /* (64) */
      } enclave_css_t;

   这个元数据结构附加到飞地二进制文件，确保运行时可以验证飞地的身份。

使用签名工具
^^^^^^^^^^^^

蓬莱提供了一个sign_tool实用工具用于签名飞地。以下是使用方法：

.. code-block:: bash

   # 签名飞地
   ./sign_tool sign -enclave your_enclave.bin -key your_key.pem -out signed_enclave.bin

签名工具支持三个主要操作：

- **sign**：一步测量并签名飞地
- **gendata**：仅生成测量数据，不签名
- **catsig**：将单独生成的签名与飞地文件组合

参考：`sign_tool.c#L371-L472 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/sign_tool.c#L371-L472>`_

运行时证明
----------

在运行时，宿主应用程序可以请求飞地的证明报告。此过程生成一个新的证明，证明飞地的身份给远程验证者。

证明API
^^^^^^^

蓬莱提供了一个简单的API用于请求证明：

.. code-block:: c

   // 包含证明数据的结构
   struct PLenclave {
     /* 其他字段 */
     struct penglai_enclave_attest_param attest_param;
   };
    
   // 使用随机数请求证明的函数
   int PLenclave_attest(struct PLenclave *PLenclave, uintptr_t nonce);

参考：`penglai-enclave.h#L21-L38 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/penglai-enclave.h#L21-L38>`_

证明流程
^^^^^^^^

运行时的证明流程涉及几个步骤：

1. **请求生成**：宿主应用程序调用 ``PLenclave_attest()`` 并传入一个新的随机数
2. **测量收集**：飞地运行时测量当前飞地状态
3. **引言生成**：飞地生成包含测量的签名引言
4. **验证**：验证者可以检查签名和测量

验证过程
--------

验证过程检查飞地的证明报告是否有效且可信：

.. code-block:: c

   int verify_enclave(struct signature_t* signature, unsigned char *message, int len, unsigned char *pubkey_arg)
   {
       int ret = 0;
       struct pubkey_t *pubkey = (struct pubkey_t *)pubkey_arg;
       ret = SM2_Verify(message, len, pubkey->xA, pubkey->yA,
           (unsigned char *)(signature->r), (unsigned char *)(signature->s));
       return ret;
   }

参考：`attest.c#L138-L145 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/attest.c#L138-L145>`_

在您的应用程序中实现证明
------------------------

要在您的蓬莱应用程序中实现证明：

1. 在开发过程中签名您的飞地
^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   ./sign_tool sign -enclave your_enclave.bin -key your_private_key.pem -out signed_enclave.bin

2. 在您的宿主应用程序中，根据需要请求证明
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: c

   // 初始化飞地
   struct PLenclave enclave;
   PLenclave_init(&enclave);
   // 从签名二进制文件创建飞地
   PLenclave_create(&enclave, &elf_file, &params);
    
   // 当需要证明时（例如，当客户端请求时）：
   uintptr_t nonce = get_nonce_from_verifier();  // 从验证者获取新鲜随机数
   int ret = PLenclave_attest(&enclave, nonce);
   if (ret != 0) {
       // 处理证明错误
   }
    
   // 将证明报告发送给验证者
   send_report_to_verifier(&enclave.attest_param);

3. 在验证者端，验证证明
^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: c

   int verify_attestation(attestation_report_t* report) {
       // 1. 使用飞地的公钥验证报告签名
       int ret = verify_enclave(&report->signature, report->measurement, 
                              HASH_SIZE, report->public_key);
       if (ret != 0) {
           return SIGNATURE_INVALID;
       }
       
       // 2. 检查飞地测量是否与预期值匹配
       if (!compare_measurements(report->measurement, expected_measurement)) {
           return MEASUREMENT_MISMATCH;
       }
       
       // 3. 验证随机数是否与发送的匹配
       if (!verify_nonce(report->nonce)) {
           return NONCE_INVALID;
       }
       
       return VERIFICATION_SUCCESS;
   }

安全考虑
--------

在您的应用程序中实现证明时：

1. **密钥管理**：安全存储私钥
2. **随机数使用**：始终使用新鲜随机数进行证明请求
3. **测量安全**：了解测量中包含和不包含的内容
4. **版本控制**：跟踪飞地版本及其预期测量
5. **验证逻辑**：实现彻底的证明报告验证

结论
----

证明是蓬莱飞地中的一个基本安全机制，它使远程方能够验证飞地的真实性和完整性。通过遵循本指南中概述的最佳实践，您可以在您的飞地应用程序中实现安全的证明，并与远程方建立可信的通信通道。

蓬莱的证明系统为构建安全的分布式应用程序提供了加密基础，这些应用程序可以受益于基于硬件的安全保证，同时减轻各种基于软件的攻击。

蓬莱中的证明遵循以下基本步骤：

1. **飞地测量**：对飞地的代码、数据和配置进行加密测量
2. **签名**：对这一测量进行加密签名
3. **验证**：允许远程方验证签名并信任飞地

蓬莱的证明基于中国加密标准：

- SM2用于非对称加密（类似于ECDSA）
- SM3用于哈希（类似于SHA-256）

证明架构
--------

蓬莱中的证明系统由三个主要组件组成：

.. mermaid::

   flowchart TB
       subgraph 开发时
           A[签名工具] -->|签名飞地| B[已签名的飞地]
       end

       subgraph 运行时
           C[验证服务] -->|验证| D[宿主应用程序]
           D -->|加载| E[飞地]
           D -->|请求证明| E
           E -->|返回引言| D
       end

       B --> D

1. **签名工具**：在开发过程中测量和签名飞地的实用工具
2. **运行时证明**：用于请求和生成证明报告的API
3. **验证机制**：用于验证证明报告的逻辑

飞地签名过程
------------

在飞地可以部署之前，它必须被签名。签名过程测量飞地并在飞地与其作者之间创建加密绑定。

飞地签名工作原理
^^^^^^^^^^^^^^^^

1. 测量生成：签名工具计算飞地的加密哈希：

   - 代码段（来自ELF文件）
   - 内存布局
   - 入口点
   - 配置参数

.. code-block:: c

   // 哈希计算包括：
   void hash_enclave(unsigned long entry_point, enclave_mem_t* enclave_mem, void* hash, 
                    uintptr_t nonce_arg, uintptr_t untrusted_ptr,
                    uintptr_t untrusted_size, uintptr_t kbuffer_ptr, uintptr_t kbuffer_size)
   {
     // 初始化SM3哈希上下文
     SM3_STATE hash_ctx;
     SM3_init(&hash_ctx);
     
     // 哈希入口点
     SM3_process(&hash_ctx, (unsigned char*)(&entry_point), sizeof(unsigned long));
     
     // 哈希配置参数
     SM3_process(&hash_ctx, (unsigned char*)(&untrusted_ptr), sizeof(unsigned long));
     SM3_process(&hash_ctx, (unsigned char*)(&untrusted_size), sizeof(unsigned long));
     SM3_process(&hash_ctx, (unsigned char*)(&kbuffer_ptr), sizeof(unsigned long));
     SM3_process(&hash_ctx, (unsigned char*)(&kbuffer_size), sizeof(unsigned long));
     
     // 哈希飞地内存页
     hash_enclave_mem(&hash_ctx, enclave_mem->enclave_root_pt,
                     (VA_BITS - RISCV_PGSHIFT) / RISCV_PGLEVEL_BITS, 0, 1);
                     
     // 包含随机数以保证新鲜性
     SM3_process(&hash_ctx, (unsigned char*)(&nonce), sizeof(uintptr_t));
     
     // 完成哈希
     SM3_done(&hash_ctx, hash);
   }

参考：`attest.c测量生成 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/attest.c#L102-L129>`_

2. **签名生成**：使用SM2签名算法对哈希进行签名：

.. code-block:: c

   void sign_enclave(struct signature_t* signature, unsigned char *message, int len, unsigned char *prikey_arg)
   {
       struct prikey_t *prikey = (struct prikey_t *)prikey_arg;
       SM2_Sign(message, len, prikey->dA, (unsigned char *)(signature->r),
           (unsigned char *)(signature->s));
   }

参考：`attest.c签名生成 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/attest.c#L131-L136>`_

3. **元数据创建**：将签名、测量（哈希）和公钥嵌入飞地二进制文件中：

.. code-block:: c

   typedef struct _enclave_css_t {        /* 160字节 */
       unsigned char enclave_hash[HASH_SIZE];          /* (32) */
       unsigned char signature[SIGNATURE_SIZE];        /* (64) */
       unsigned char user_pub_key[PUBLIC_KEY_SIZE];    /* (64) */
   } enclave_css_t;

参考：`attest.h#L10-L14 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/attest.h#L10-L14>`_

使用签名工具
^^^^^^^^^^^^

蓬莱提供了一个sign_tool实用工具用于签名飞地。以下是使用方法：

.. code-block:: bash

   # 签名飞地
   ./sign_tool sign -enclave your_enclave.bin -key your_key.pem -out signed_enclave.bin

签名工具支持三个主要操作：

- **sign**：一步测量并签名飞地
- **gendata**：仅生成测量数据，不签名
- **catsig**：将单独生成的签名与飞地文件组合

参考：`sign_tool.c#L371-L472 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/sign_tool.c#L371-L472>`_

运行时证明
----------

在运行时，宿主应用程序可以请求飞地的证明报告。此过程生成一个新的证明，证明飞地的身份给远程验证者。

证明API
^^^^^^^

蓬莱提供了一个简单的API用于请求证明：

.. code-block:: c

   // 包含证明数据的结构
   struct PLenclave {
     /* 其他字段 */
     struct penglai_enclave_attest_param attest_param;
   };
    
   // 使用随机数请求证明的函数
   int PLenclave_attest(struct PLenclave *PLenclave, uintptr_t nonce);

参考：`penglai-enclave.h#L21-L38 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/host/include/penglai-enclave.h#L21-L38>`_

证明流程
^^^^^^^^

运行时的证明流程涉及几个步骤：

1. **请求生成**：宿主应用程序调用 ``PLenclave_attest()`` 并传入一个新的随机数
2. **测量收集**：飞地运行时测量当前飞地状态
3. **引言生成**：飞地生成包含测量的签名引言
4. **验证**：验证者可以检查签名和测量

验证过程
--------

验证过程检查飞地的证明报告是否有效且可信：

.. code-block:: c

   int verify_enclave(struct signature_t* signature, unsigned char *message, int len, unsigned char *pubkey_arg)
   {
       int ret = 0;
       struct pubkey_t *pubkey = (struct pubkey_t *)pubkey_arg;
       ret = SM2_Verify(message, len, pubkey->xA, pubkey->yA,
           (unsigned char *)(signature->r), (unsigned char *)(signature->s));
       return ret;
   }

参考：`attest.c#L138-L145 <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/sign_tool/attest.c#L138-L145>`_

在您的应用程序中实现证明
------------------------

要在您的蓬莱应用程序中实现证明：

1. 在开发过程中签名您的飞地
^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: bash

   ./sign_tool sign -enclave your_enclave.bin -key your_private_key.pem -out signed_enclave.bin

2. 在您的宿主应用程序中，根据需要请求证明
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: c

   // 初始化飞地
   struct PLenclave enclave;
   PLenclave_init(&enclave);
   // 从签名二进制文件创建飞地
   PLenclave_create(&enclave, &elf_file, &params);
    
   // 当需要证明时（例如，当客户端请求时）：
   uintptr_t nonce = get_nonce_from_verifier();  // 从验证者获取新鲜随机数
   int ret = PLenclave_attest(&enclave, nonce);
   if (ret != 0) {
       // 处理证明错误
   }
    
   // 将证明报告发送给验证者
   send_report_to_verifier(&enclave.attest_param);

3. 在验证者端，验证证明
^^^^^^^^^^^^^^^^^^^^^^^

.. code-block:: c

   int verify_attestation(attestation_report_t* report) {
       // 1. 使用飞地的公钥验证报告签名
       int ret = verify_enclave(&report->signature, report->measurement, 
                              HASH_SIZE, report->public_key);
       if (ret != 0) {
           return SIGNATURE_INVALID;
       }
       
       // 2. 检查飞地测量是否与预期值匹配
       if (!compare_measurements(report->measurement, expected_measurement)) {
           return MEASUREMENT_MISMATCH;
       }
       
       // 3. 验证随机数是否与发送的匹配
       if (!verify_nonce(report->nonce)) {
           return NONCE_INVALID;
       }
       
       return VERIFICATION_SUCCESS;
   }

安全考虑
--------

在您的应用程序中实现证明时：

1. **密钥管理**：安全存储私钥
2. **随机数使用**：始终使用新鲜随机数进行证明请求
3. **测量安全**：了解测量中包含和不包含的内容
4. **版本控制**：跟踪飞地版本及其预期测量
5. **验证逻辑**：实现彻底的证明报告验证

结论
----

证明是蓬莱飞地中的一个基本安全机制，它使远程方能够验证飞地的真实性和完整性。通过遵循本指南中概述的最佳实践，您可以在您的飞地应用程序中实现安全的证明，并与远程方建立可信的通信通道。

蓬莱的证明系统为构建安全的分布式应用程序提供了加密基础，这些应用程序可以受益于基于硬件的安全保证，同时减轻各种基于软件的攻击。

证明系统组件
------------

蓬莱的证明架构包含以下关键组件：

1. **签名工具**：在开发过程中测量和签名飞地的实用工具
2. **运行时证明**：用于请求和生成证明报告的API
3. **验证机制**：用于验证证明报告的逻辑

飞地签名过程
------------

在飞地可以部署之前，它必须被签名。签名过程测量飞地并在飞地与其作者之间创建加密绑定。

飞地签名工作原理
^^^^^^^^^^^^^^^^

1. **测量生成**：签名工具计算飞地的加密哈希：

   - 代码段（来自ELF文件）

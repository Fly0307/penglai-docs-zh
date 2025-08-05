密码服务概述
============

蓬莱飞地SDK为安全飞地应用提供了全面的加密服务，重点关注机密性、完整性和真实性。本文档概述了SDK中可用的加密功能、它们如何与飞地架构集成以及其实际用法的示例。

蓬莱的加密服务主要基于中国国家加密标准（GM/T系列），同时保持与国际标准的兼容性。核心组件包括：

.. list-table:: 加密组件概览
   :header-rows: 1
   :widths: 20 20 60

   * - 组件
     - 目的
     - 主要特性
   * - **SM2**
     - 椭圆曲线加密
     - 密钥生成、签名、验证
   * - **SM3**
     - 加密哈希
     - 256位哈希函数（类似于SHA-256）
   * - **SM4**
     - 对称加密
     - 128位块加密（类似于AES）
   * - **随机**
     - 安全随机性
     - 伪随机数生成
   * - **数据封存**
     - 受保护的存储
     - 加密数据以进行持久存储

架构
----

蓬莱中的加密服务采用分层架构实现：

.. mermaid::

   graph TD
       A[主机应用] --> B[主机GM API]
       B --> C[核心加密实现]
       C --> D[MIRACL库]
       E[飞地应用] --> F[GM API层]
       F --> C
       F --> G[随机数生成]

GM（国密）库设计用于在 **飞地内部** 和 **主机环境** 中工作，提供跨这些边界的统一API。实现基于商用密码检测中心的参考实现，并进行了修改以支持蓬莱RISC-V TEE环境。

关键服务和API
-------------

随机数生成
^^^^^^^^^^

安全随机数生成是加密操作的基础。SDK提供了两个基本函数：

.. code-block:: c

   // 设置随机种子以初始化随机数生成器
   void penglai_set_rand_seed(unsigned int seed);
    
   // 生成指定大小的随机字节
   void penglai_read_rand(unsigned char rand[], int size);

椭圆曲线加密（SM2）
^^^^^^^^^^^^^^^^^^^

SM2基于椭圆曲线加密提供公钥加密能力。关键API包括：

.. code-block:: c

   // 生成SM2密钥对（私钥和公钥）
   int SM2_KeyGeneration(unsigned char PriKey[], unsigned char Px[], unsigned char Py[]);
    
   // 从现有私钥生成公钥
   int SM2_make_pubkey(unsigned char PriKey[], unsigned char Px[], unsigned char Py[]);
    
   // 使用SM2对消息进行签名
   int SM2_Sign(unsigned char *message, int len, unsigned char d[], unsigned char R[], unsigned char S[]);
    
   // 验证SM2签名
   int SM2_Verify(unsigned char *message, int len, unsigned char Px[], unsigned char Py[], unsigned char R[], unsigned char S[]);

加密哈希（SM3）
^^^^^^^^^^^^^^^

SM3是一种加密哈希函数，生成256位哈希值。其API包括：

.. code-block:: c

   // 从消息中一次性计算哈希
   void SM3_256(unsigned char buf[], int len, unsigned char hash[]);
    
   // 分步骤对流数据进行哈希
   void SM3_init(SM3_STATE *md);
   void SM3_process(SM3_STATE *md, unsigned char buf[], int len);
   void SM3_done(SM3_STATE *md, unsigned char *hash);

对称加密（SM4）
^^^^^^^^^^^^^^^

SM4是一种128位块加密，提供对称加密。核心API包括：

.. code-block:: c

   // 从主密钥生成轮密钥
   void SM4_KeySchedule(const unsigned char MK[], unsigned int rk[]);
    
   // 加密明文块
   void SM4_Encrypt(const unsigned char MK[], unsigned char PlainText[], unsigned char CipherText[]);
    
   // 解密密文块
   void SM4_Decrypt(const unsigned char MK[], unsigned char CipherText[], unsigned char PlainText[]);

SDK还提供了不同块加密模式（如CBC和OCB）的实现，如测试示例所示。

实际用法示例
------------

示例1：SM2签名验证
^^^^^^^^^^^^^^^^^^

此示例演示如何验证SM2签名与消息的一致性：

.. code-block:: c

   #include "SM2_sv.h"
    
   // 要验证的消息
   unsigned char message[32] = { /* 消息数据 */ };
   int message_len = 32;
    
   // 公钥组件
   unsigned char pubkey_x[32] = { /* 公钥x坐标 */ };
   unsigned char pubkey_y[32] = { /* 公钥y坐标 */ };
    
   // 签名组件
   unsigned char signature_r[32] = { /* 签名r组件 */ };
   unsigned char signature_s[32] = { /* 签名s组件 */ };
    
   // 验证签名
   int result = SM2_Verify(message, message_len, pubkey_x, pubkey_y, signature_r, signature_s);
   if (result == 0) {
       // 签名有效
   } else {
       // 签名验证失败
   }

示例2：随机数生成
^^^^^^^^^^^^^^^^^

此示例展示如何生成用于加密的随机值：

.. code-block:: c

   #include "Random.h"
    
   // 设置随机种子
   unsigned int seed = /* 获取一个安全的种子值 */;
   penglai_set_rand_seed(seed);
    
   // 生成16字节的随机数据（例如，用于SM4密钥）
   unsigned char random_key[16];
   penglai_read_rand(random_key, 16);

与飞地架构的集成
----------------

加密服务设计用于在蓬莱飞地安全模型中使用。关键的集成点包括：

1. **数据封存**：在需要将敏感数据存储在飞地外部时提供保护
2. **安全密钥管理**：在飞地内存中保护加密密钥
3. **认证**：提供机制以验证飞地和主机的身份

验证加密实现
------------

SDK中的每个加密算法都包含一个自检功能，用于将实现与已知测试向量进行验证：

.. code-block:: c

   // 验证SM2实现是否正确
   int sm2_check = SM2_SelfCheck();
    
   // 验证SM3实现是否正确
   int sm3_check = SM3_SelfCheck();
    
   // 验证SM4实现是否正确
   int sm4_check = SM4_SelfCheck();

这些函数在初始化期间很有用，以确保加密原语功能正常。

摘要
----

蓬莱SDK提供了一整套主要基于中国国家加密标准（GM/T系列）的加密服务。这些服务支持安全的：

- 密钥生成和管理
- 数字签名和验证
- 加密哈希
- 对称加密和解密
- 安全随机数生成
- 数据封存以进行受保护的存储

这些加密原语为构建能够在不信任环境中保护敏感数据和操作的安全飞地应用奠定了基础。

.. seealso::
   
   - :doc:`sm2-sm3-sm4-support_zh` - 国密算法详细说明
   - :doc:`data-sealing_zh` - 数据封存功能
   - :doc:`api-reference_zh` - 完整API参考

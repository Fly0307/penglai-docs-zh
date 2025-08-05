SM2/SM3/SM4支持
===============

蓬莱SDK提供了对中国国家密码标准——商密（SM）密码算法的全面支持。这些算法对于需要符合中国监管标准的应用至关重要，并且可以在安全飞地内使用，进行具有强安全保证的密码操作。

商密（SM）密码标准简介
------------------------

商密密码标准是一套由中国开发并批准为国家标准的算法。蓬莱SDK包括对三种主要SM算法的支持：

.. list-table::
   :widths: 10 15 35 20
   :header-rows: 1

   * - 算法
     - 类型
     - 描述
     - 类似于
   * - SM2
     - 公钥密码学
     - 用于数字签名和密钥交换的椭圆曲线算法
     - ECDSA with P-256
   * - SM3
     - 密码哈希
     - 256位哈希函数
     - SHA-256
   * - SM4
     - 对称加密
     - 128位块密码，密钥长度为128位
     - AES-128

参考：`SM2_sv.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/gm/include/SM2_sv.h>`_，`SM3.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/gm/include/SM3.h>`_，`SM4.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/gm/include/SM4.h>`_

在蓬莱SDK中的实现
--------------------

蓬莱SDK将SM密码算法组织在一个专用的 ``gm`` 库中，该库可以被主机应用程序和飞地使用。实现结构如下：

.. code-block::

    lib/gm/
    ├── include/       # 定义API接口的头文件
    │   ├── Random.h   # 随机数生成
    │   ├── SM2_sv.h   # SM2签名和验证
    │   ├── SM3.h      # SM3哈希
    │   ├── SM4.h      # SM4基本块密码
    │   └── SM4_Enc.h  # SM4加密模式（CBC, OCB）
    └── source/        # 实现文件

对于SM2所需的数学运算，实现利用了MIRACL（多精度整数和有理数算术密码库），该库包含在 ``miracl/`` 子目录中。

参考：`lib/gm/include <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/gm/include>`_，`lib/gm/source <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/gm/source>`_

SM2：公钥密码学
-----------------

SM2是一种基于椭圆曲线的公钥密码算法，提供以下功能：

- 数字签名生成和验证
- 密钥对生成
- 密钥交换

关键API函数
^^^^^^^^^^^^

.. code-block:: c

    // 生成密钥对
    int SM2_KeyGeneration(unsigned char PriKey[], unsigned char Px[], unsigned char Py[]);
     
    // 从私钥生成公钥
    int SM2_make_pubkey(unsigned char PriKey[], unsigned char Px[], unsigned char Py[]);
     
    // 对消息进行签名
    int SM2_Sign(unsigned char *message, int len, unsigned char d[], 
                 unsigned char R[], unsigned char S[]);
     
    // 验证签名
    int SM2_Verify(unsigned char *message, int len, unsigned char Px[], 
                  unsigned char Py[], unsigned char R[], unsigned char S[]);

SM2示例用法
^^^^^^^^^^^^

以下是使用SM2进行数字签名验证的方法：

.. code-block:: c

    // 私钥（通常安全生成）
    unsigned char privateKey[32] = {...};
     
    // 生成对应的公钥
    unsigned char pubX[32], pubY[32];
    SM2_make_pubkey(privateKey, pubX, pubY);
     
    // 要签名的消息（通常是一个哈希）
    unsigned char message[32] = {...};
     
    // 签名组件
    unsigned char r[32], s[32];
     
    // 生成签名
    SM2_Sign(message, 32, privateKey, r, s);
     
    // 后续验证签名
    int verified = SM2_Verify(message, 32, pubX, pubY, r, s);
    if (!verified) {
        // 签名有效
    }

参考：`test_sm2.c <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/gm_test_enclaves/test_sm2.c>`_，`SM2_sv.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/gm/include/SM2_sv.h>`_

SM3：哈希函数
--------------

SM3是一种密码哈希函数，生成256位的哈希值。它常用于消息完整性验证，也是数字签名方案的一部分。

关键API函数
^^^^^^^^^^^^

.. code-block:: c

    // 一次性哈希
    void SM3_256(unsigned char buf[], int len, unsigned char hash[]);
     
    // 初始化哈希状态
    void SM3_init(SM3_STATE *md);
     
    // 处理数据块
    void SM3_process(SM3_STATE *md, unsigned char buf[], int len);
     
    // 完成并获取哈希
    void SM3_done(SM3_STATE *md, unsigned char *hash);

SM3用法示例
^^^^^^^^^^^^

对于单次哈希：

.. code-block:: c

    unsigned char message[] = "Message to hash";
    unsigned char hash[32];
     
    // 一步生成哈希
    SM3_256(message, strlen(message), hash);

对于增量哈希：

.. code-block:: c

    SM3_STATE md;
    unsigned char hash[32];
     
    // 初始化哈希状态
    SM3_init(&md);
     
    // 分块处理数据
    SM3_process(&md, chunk1, chunk1_len);
    SM3_process(&md, chunk2, chunk2_len);
     
    // 完成并获取哈希值
    SM3_done(&md, hash);

参考：`SM3.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/gm/include/SM3.h>`_

SM4：对称加密
--------------

SM4是一种类似于AES的块密码，块大小为128位，密钥长度为128位。蓬莱SDK提供SM4的两种主要操作模式：

1. **CBC（密码块链）** - 用于保密性
2. **OCB（偏移码本）** - 用于认证加密（AEAD）

关键API函数
^^^^^^^^^^^^

基本SM4：

.. code-block:: c

    // 从主密钥生成轮密钥
    void SM4_KeySchedule(const unsigned char MK[], unsigned int rk[]);
     
    // 加密单个块
    void SM4_Encrypt(const unsigned char MK[], unsigned char PlainText[], 
                    unsigned char CipherText[]);
     
    // 解密单个块
    void SM4_Decrypt(const unsigned char MK[], unsigned char CipherText[], 
                    unsigned char PlainText[]);

SM4-CBC模式：

.. code-block:: c

    // 使用CBC模式加密数据
    int SM4_CBC_Encrypt(const unsigned char *Key, const unsigned char *IV,
                       const unsigned char PlainText[], int PlainTextLen,
                       unsigned char CipherText[], int CipherTextLen);
     
    // 使用CBC模式解密数据
    int SM4_CBC_Decrypt(const unsigned char *Key, const unsigned char *IV,
                       const unsigned char CipherText[], int CipherTextLen,
                       unsigned char PlainText[], int PlainTextLen);

SM4-OCB模式（认证加密）：

.. code-block:: c

    // 带认证的加密
    void SM4_OCB_Encrypt(const unsigned char key[16], const unsigned char nonce[16],
                        unsigned int nonce_length, const unsigned char *message,
                        unsigned int message_length, const unsigned char *associated_data,
                        int associated_data_length, unsigned char *out);
     
    // 带认证验证的解密
    int SM4_OCB_Decrypt(const unsigned char key[16], const unsigned char nonce[16],
                       unsigned int nonce_length, const unsigned char *encrypted,
                       unsigned int encrypted_length, const unsigned char *associated_data,
                       int associated_data_length, unsigned char *out);

SM4-CBC示例用法
^^^^^^^^^^^^^^^^

.. code-block:: c

    unsigned char key[16], iv[16];
    unsigned char plaintext[256];
    unsigned char ciphertext[256];
    unsigned char decrypttext[256];
     
    // 生成随机密钥和IV
    penglai_read_rand(key, 16);
    penglai_read_rand(iv, 16);
     
    int plaintextLen = 100; // 示例长度
    int ciphertextLen = CBC_CipherText_Len(plaintextLen);
     
    // 加密数据
    int encLen = SM4_CBC_Encrypt(key, iv, plaintext, plaintextLen, 
                               ciphertext, ciphertextLen);
     
    // 解密数据
    int decLen = SM4_CBC_Decrypt(key, iv, ciphertext, ciphertextLen, 
                               decrypttext, plaintextLen);

参考：`SM4_Enc.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/gm/include/SM4_Enc.h>`_，`test_sm4_cbc.c <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/gm_test_enclaves/test_sm4_cbc.c>`_

SM4-OCB示例用法
^^^^^^^^^^^^^^^^

OCB模式在单次操作中提供保密性和认证，比使用单独的加密和MAC算法更高效：

.. code-block:: c

    unsigned char key[16], iv[16];
    unsigned char plaintext[42] = {...};
    unsigned char add_data[48] = {...}; // 关联数据（认证但不加密）
     
    int plaintextLen = 42;
    int ciphertextLen = OCB_CipherText_Len(plaintextLen);
    unsigned char cipher_with_tag[ciphertextLen + OCB_TAG_SIZE];
    unsigned char decrypttext[plaintextLen];
     
    // 带认证的加密
    SM4_OCB_Encrypt(key, iv, 16, plaintext, plaintextLen, 
                   add_data, sizeof(add_data), cipher_with_tag);
     
    // 带认证验证的解密
    int ret = SM4_OCB_Decrypt(key, iv, 16, cipher_with_tag, ciphertextLen, 
                             add_data, sizeof(add_data), decrypttext);
     
    if (ret == 0) {
        // 认证成功
    } else {
        // 认证失败 - 密文或标签被篡改
    }

参考：`SM4_Enc.h <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/lib/gm/include/SM4_Enc.h>`_，`test_sm4_ocb.c <https://github.com/Penglai-Enclave/penglai-sdk/blob/master/demo/gm_test_enclaves/test_sm4_ocb.c>`_

随机数生成
-----------

安全的随机数生成对于密钥生成和初始化向量等密码操作至关重要。蓬莱SDK通过 ``Random.h`` 接口提供了一个伪随机数生成器。

.. code-block:: c

    // 为随机数生成器设置种子
    void penglai_set_rand_seed(unsigned int seed);
     
    // 生成随机字节
    void penglai_read_rand(unsigned char rand[], int size);

用法示例
^^^^^^^^^

.. code-block:: c

    // 设置随机种子（生产环境中应使用真正的随机源）
    unsigned int seed = /* 获取安全的随机种子 */;
    penglai_set_rand_seed(seed);
     
    // 生成随机密钥
    unsigned char key[16];
    penglai_read_rand(key, 16);
     
    // 生成随机IV
    unsigned char iv[16];
    penglai_read_rand(iv, 16);

使用SM密码算法的最佳实践
--------------------------

1. **适当的密钥管理**：

   - 不要在应用程序中硬编码加密密钥
   - 在可用时使用基于硬件的密钥存储
   - 使用密钥派生函数从主密钥派生工作密钥

2. **安全的随机数生成**：

   - 总是为随机数生成器提供真正的随机数据作为种子
   - 在生产环境中，尽可能使用硬件随机数生成器

3. **算法选择**：

   - 使用SM2进行数字签名和密钥交换
   - 使用SM3进行安全哈希和消息完整性验证
   - 当仅需保密性时使用SM4-CBC
   - 当需要保密性和认证时使用SM4-OCB

4. **数据安全考虑**：

   - 不要在同一密钥下重复使用IV/nonce
   - 在需要加密时始终认证敏感数据
   - 在信任解密数据之前验证签名和认证标签

结论
-----

蓬莱SDK提供的SM2、SM3和SM4密码算法为需要符合中国密码标准的应用提供了完整的解决方案。这些算法可以在安全飞地内使用，为数字签名、安全哈希和数据加密等敏感操作提供强安全保证。

通过遵循本指南中概述的最佳实践，并了解每种算法的正确用法，开发者可以实现在符合中国密码标准的同时保持高安全性的安全应用程序。

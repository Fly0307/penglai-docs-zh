快速开始
========

Penglai-Enclave 概述
--------------------
Penglai Enclave 是一个基于 RISC-V 的开源飞地系统，适用于多种场景。

Penglai 飞地有两个主要系列：

+ **Penglai-TVM:** 
  它通过保护页表（Guarded page table）的纯软件实现来实现可扩展的飞地系统（保护页表的详细信息可以在我们的 `OSDI 论文 <https://ipads.se.sjtu.edu.cn/zh/publications/FengOSDI21-preprint.pdf>`_ 中找到）。 
  借助我们的可扩展设计，Penglai-TVM 可以实现可扩展的内存保护、零拷贝通信和飞地快速启动。您可以在 `TVM仓库 <https://github.com/Penglai-Enclave/Penglai-Enclave-TVM>`_ 获取 Penglai-TVM 的源代码。

+ **Penglai-PMP:**
  它利用 PMP/sPMP 来保护飞地内存。sPMP 是我们的新硬件扩展，稍后将作为 RISC-V MPU（您可以在 sPMP `白皮书 <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP/blob/master/Proposal-of-sPMP.pdf>`_ 中找到更多信息）。
  Penglai-PMP 版本更轻量级，可用于物联网设备。您可以在 `PMP仓库 <https://github.com/Penglai-Enclave/Penglai-Enclave-sPMP>`_ 获取 Penglai-PMP 的源代码。

快速开始
--------
Penglai 飞地可以支持多个平台：

.. toctree::
    :maxdepth: 1
 
    Running-Penglai-TVM-with-QEMU_zh.rst
    Running-Penglai-TVM-with-FPGABoard_zh.rst
    Running-Penglai-PMP-with-QEMU_zh.rst

教程
----

您可以参考以下教程来了解 Penglai 的具体使用：

.. toctree::
    :maxdepth: 1
 
    ../Tutorials/Tutorial-index_zh.rst

---
title: "Minisign 2：用于文件的 SLH-DSA 后量子签名"
date: 2026-12-06T18:00:00+03:00
weight: 22
description: "技术笔记：Minisign 2 增加了 SLH-DSA 后量子签名（FIPS 205）。三条命令即可试用，附真实输出、各实现的版本，以及我打算用在哪里。"
---

**导语：** Minisign 用于给文件签名并验证签名。它不需要选择算法和参数，公钥很短，主要命令只有三条。第二版增加了 SLH-DSA 后量子签名（FIPS 205，原名 SPHINCS+），格式保持不变。下面是：变了什么、怎么试用、我打算用在哪里。

日期：2026 年 12 月 6 日。版本已于 2026 年 12 月 6 日与各仓库核对。

## 第二版换了签名算法，格式没有变

Minisign 出现在 2015 年，是 PGP 在文件签名上的替代品：规范很小，界面简单，密钥短，方便复制。第一版用 Ed25519 签名。第二版增加了 SLH-DSA，这是 NIST 在 FIPS 205 中标准化的保守哈希方案，使用 SLH-DSA-SHA2-128s 参数集。在 128 位安全级别下，公钥仍然是 32 字节，与 Ed25519 公钥相同。SLH-DSA 签名本身是 7856 字节，在我的实测中，带注释的签名文件是 10.6 KB。

足够大的量子计算机一旦建成，就能攻破 Ed25519。目前没有已知的量子算法能攻破 SLH-DSA。

代价是速度。在我的机器上，签名一个文件约 0.44 秒，验证约 1 毫秒（AMD Ryzen 9 9950X）。密钥带密码时约 1.5 秒，多出来的时间用于解密密钥。作者写道，对更新签名来说这个差别察觉不到。

作者考虑过 FAEST：密钥和签名都很小，只依赖对称原语。他没有采用，因为 NIST 还没有标准化，而签名格式需要稳定多年。

密钥和签名的格式相同，只有标签变成 `minisign2`。推荐的文件名是 `minisign2.key`、`minisign2.pub` 和 `<文件>.minisig2`。Ed25519 的密钥和签名继续可用，`-E` 参数用于创建或选择这类密钥对。旧版本（minisign 0.12 及更早）无法验证 SLH-DSA 签名。SLH-DSA 签名是随机化的：同一个文件的两次签名并不相同。

签名里有一行可信注释（trusted comment）：没有私钥就无法修改的元数据。里面可以放版本、日期或文件名，这可以防止回滚到旧版本：从签名能看出文件比预期的旧。在 SLH-DSA 签名中，可信注释由签名本身覆盖，没有单独的一行。

容器和 OCI 镜像有专门的工具 cosign（Sigstore 项目）：它给镜像签名，并把签名存放在注册表里镜像的旁边。Minisign 我留给普通文件。

## 密钥、签名和验证只需三条命令

截至 2026 年 12 月 6 日，有三个实现支持 minisign2：minisign 2.0.0（12 月 5 日发布）、Minizign 0.2.1（Zig，0.2.0 于 12 月 4 日发布，0.2.1 于 12 月 5 日发布）和 go-minisign v0.3.0（Go 库，12 月 5 日）。下面是 minisign 2.0.0 的命令，输出是真实的。

默认情况下，`minisign -G` 把私钥放到 `~/.minisign/minisign2.key`，把公钥放到当前目录的 `minisign2.pub`。我用 `-s` 和 `-p` 参数指定了这两个路径。这个密钥是一次性的，在临时目录里生成。

```console
$ minisign -G -s minisign2.key -p minisign2.pub
Please enter a password to protect minisign2.key.

Password:
Password (one more time):
Deriving a key from the password in order to encrypt the secret key... done

The secret key was saved as minisign2.key - Keep it secret!
The public key was saved as minisign2.pub - That one can be public.

Files signed using this key pair can be verified with the following command:

minisign -Vm <file> -P U0zeHACORGiXO2JkIe0ucVY32HW7HWUpAmGImHBh7yEtuVmgc4Ct2tJ9

minisign 0.12 and earlier can't verify signatures made with this key pair.
```

带可信注释的文件签名：

```console
$ minisign -S -s minisign2.key -m file.txt -t "test file, minisign 2.0.0"
Password (minisign2.key):
Deriving a key from the password and decrypting the secret key... done
```

生成的 `file.txt.minisig2`。验证：

```console
$ minisign -Vm file.txt -p minisign2.pub
Signature and comment signature verified
Trusted comment: test file, minisign 2.0.0
```

只要文件里改动一个字节，验证就会失败，输出 `Signature verification failed`，返回码为 1。签名文件由三行组成：不可信注释、base64 编码的签名本身和可信注释。写脚本时可以用 `-Q`（只打印可信注释）和 `-P`（用字符串传入公钥）。默认情况下，可信注释里是时间戳和文件名。

Minizign 的短参数相同：`minizign -G -s minisign2.key -p minisign2.pub`、`minizign -S -s minisign2.key -m file.txt`、`minizign -V -p minisign2.pub -m file.txt`。作者把 Minizign 称为参考实现，新功能先出现在它里面。go-minisign 只能作为库使用。

## 我打算用在哪里

1. 给编码智能体交给评审的 git bundle 签名。可信注释里放分支名和提交 id，评审端验证签名并核对是否与预期一致。这样分支在路上不会被替换。
2. 给 mess.systems 公开项目的发布产物签名。公钥放在仓库和 README 里，旁边写上验证命令。

## 来源

- Frank Denis. Minisign 2 is here，2026 年 12 月 4 日：https://00f.net/2026/12/04/minisign2/
- minisign 2.0.0：https://github.com/jedisct1/minisign/releases/tag/2.0.0
- Minizign 0.2.0 和 0.2.1：https://github.com/jedisct1/zig-minisign/releases
- go-minisign v0.3.0：https://github.com/jedisct1/go-minisign/releases/tag/v0.3.0
- Minisign 文档，SLH-DSA 签名格式：https://jedisct1.github.io/minisign/
- FIPS 205，Stateless Hash-Based Digital Signature Standard：https://csrc.nist.gov/pubs/fips/205/final
- cosign，容器签名：https://docs.sigstore.dev/cosign/signing/signing_with_containers/

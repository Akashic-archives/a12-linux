// SPDX-License-Identifier: GPL-2.0-only
// Copyright (c) 2026 Akashic-archives
// Helper for sign-gsi.py. Reads one job per line on standard input:
//   certs            FILE            -> prints SHA-256, FILE, certificate owner
//   sign KEYSTORE    IN \t OUT \t ALIAS
import com.android.apksig.ApkSigner;
import com.android.apksig.ApkVerifier;
import java.io.*;
import java.security.*;
import java.security.cert.X509Certificate;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

public class ApkKeys {
    static String describe(String path) throws Exception {
        var result = new ApkVerifier.Builder(new File(path)).setMinCheckedPlatformVersion(34).build().verify();
        if (!result.isVerified()) throw new IOException("bad signature: " + path + " " + result.getErrors());
        X509Certificate cert = result.getSignerCertificates().get(0);
        byte[] hash = MessageDigest.getInstance("SHA-256").digest(cert.getEncoded());
        return HexFormat.of().formatHex(hash) + "\t" + path + "\t" + cert.getSubjectX500Principal().getName();
    }

    public static void main(String[] args) throws Exception {
        List<String> jobs = new BufferedReader(new InputStreamReader(System.in)).lines().toList();
        Map<String, ApkSigner.SignerConfig> keys = new HashMap<>();
        if (args[0].equals("sign")) {
            char[] pass = System.getenv("KEYPASS").toCharArray();
            KeyStore store = KeyStore.getInstance(new File(args[1]), pass);
            for (String alias : Collections.list(store.aliases()))
                keys.put(alias, new ApkSigner.SignerConfig.Builder(alias, (PrivateKey) store.getKey(alias, pass),
                        List.of((X509Certificate) store.getCertificate(alias))).build());
        }
        Map<String, String> output = new ConcurrentHashMap<>();
        jobs.parallelStream().forEach(job -> {
            try {
                if (keys.isEmpty()) { output.put(job, describe(job)); return; }
                String[] f = job.split("\t");
                ApkSigner.SignerConfig key = keys.get(f[2].toLowerCase(Locale.ROOT));
                if (key == null) throw new IOException("no key named " + f[2]);
                new ApkSigner.Builder(List.of(key)).setInputApk(new File(f[0])).setOutputApk(new File(f[1]))
                        .setMinSdkVersion(28).setV1SigningEnabled(false).setV2SigningEnabled(true)
                        .setV3SigningEnabled(true).setV4SigningEnabled(false)
                        .setOtherSignersSignaturesPreserved(false).setAlignmentPreserved(true).build().sign();
            } catch (Exception e) { throw new RuntimeException(job, e); }
        });
        for (String job : jobs) if (output.containsKey(job)) System.out.println(output.get(job));
    }
}

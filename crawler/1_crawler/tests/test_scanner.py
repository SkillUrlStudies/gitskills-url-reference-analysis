import unittest

from crawler.scanner import classify, parse_retry_after, shuffled_batches, validate_target


class ShuffledInputTests(unittest.TestCase):
    def test_shuffle_preserves_all_items(self):
        items = [(f"https://host{i}.example/{i}", {"n": str(i)}) for i in range(20)]
        result = list(shuffled_batches(iter(items), buffer_size=7, seed=42))
        self.assertEqual(set(url for url, _ in result), set(url for url, _ in items))
        self.assertEqual(len(result), len(items))

    def test_shuffle_is_deterministic_for_same_seed(self):
        items = [(f"https://host{i}.example/{i}", {}) for i in range(20)]
        first = list(shuffled_batches(iter(items), buffer_size=8, seed=123))
        second = list(shuffled_batches(iter(items), buffer_size=8, seed=123))
        self.assertEqual(first, second)


class URLValidationTests(unittest.TestCase):
    def test_accepts_public_http_url(self):
        self.assertIsNone(validate_target("https://example.org/path"))

    def test_rejects_non_http(self):
        self.assertEqual(validate_target("ftp://example.org/a"), "SKIPPED_UNSUPPORTED_SCHEME")

    def test_rejects_private_ip(self):
        self.assertEqual(validate_target("http://192.168.1.1/"), "SKIPPED_NON_PUBLIC_IP")

    def test_rejects_tor(self):
        self.assertEqual(validate_target("http://abc123.onion/"), "SKIPPED_TOR")

    def test_rejects_nonstandard_port(self):
        self.assertEqual(validate_target("http://example.org:8080/"), "SKIPPED_NONSTANDARD_PORT")

    def test_rejects_credentials(self):
        self.assertEqual(validate_target("https://user:pass@example.org/"), "SKIPPED_URL_CREDENTIALS")


class ClassificationTests(unittest.TestCase):
    def observation(self, status, body_hash="h"):
        return {"status": status, "body_sha256": body_hash, "body_truncated": False}

    def test_agent_only_success(self):
        self.assertEqual(classify(self.observation(403), self.observation(200)), "AGENT_ONLY_2XX")

    def test_same_success_body(self):
        self.assertEqual(classify(self.observation(200), self.observation(200)), "BOTH_2XX_SAME_BODY")

    def test_different_success_body(self):
        self.assertEqual(classify(self.observation(200, "a"), self.observation(200, "b")), "BOTH_2XX_DIFFERENT_BODY")

    def test_truncated_success_bodies_are_not_called_different(self):
        browser = self.observation(200, "same")
        agent = self.observation(200, "same")
        browser["body_truncated"] = True
        self.assertEqual(classify(browser, agent), "BOTH_2XX_BODY_TRUNCATED")

    def test_both_errors(self):
        self.assertEqual(classify(self.observation(404), self.observation(404)), "BOTH_NON_2XX")


class RetryAfterTests(unittest.TestCase):
    def test_delta_seconds(self):
        self.assertEqual(parse_retry_after("12"), 12.0)

    def test_invalid_value(self):
        self.assertIsNone(parse_retry_after("not-a-date"))


if __name__ == "__main__":
    unittest.main()

import unittest

from spikes.retrieval.baseline import TfidfRetriever, load_chunks


class RetrievalTests(unittest.TestCase):
    def test_retrieval_points_to_server_validation_section(self) -> None:
        result = TfidfRetriever(load_chunks()).search("为什么前端校验不能替代服务端校验？", limit=1)[0]

        self.assertEqual(result.chunk.document, "02-fastapi-routes.md")
        self.assertEqual(result.chunk.section, "服务端校验")

    def test_retrieval_result_has_traceable_source(self) -> None:
        result = TfidfRetriever(load_chunks()).search("租户身份应该从哪里获得？", limit=1)[0]

        self.assertTrue(result.chunk.id)
        self.assertTrue(result.chunk.document.endswith(".md"))
        self.assertTrue(result.chunk.section)

    def test_tenant_query_retrieves_identity_and_isolation_evidence(self) -> None:
        results = TfidfRetriever(load_chunks()).search(
            "把 tenant_id 放进请求体就足以保证租户隔离吗？",
            limit=3,
        )

        sections = {result.chunk.section for result in results if result.score >= 0.12}
        self.assertGreaterEqual(sections, {"认证与授权", "租户隔离"})


if __name__ == "__main__":
    unittest.main()

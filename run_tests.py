#!/usr/bin/env python3
"""测试运行器 - 运行所有单元测试和集成测试"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run_tests():
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    test_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests")
    suite.addTests(loader.discover(start_dir=test_dir, pattern="test_*.py"))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 60)
    print(f"测试总数: {result.testsRun}")
    print(f"通过: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    print("=" * 60)

    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)

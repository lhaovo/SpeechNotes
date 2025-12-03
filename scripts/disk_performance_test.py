#!/usr/bin/env python3
"""
硬盘存储性能测试工具
支持本地存储和MinIO的性能测试
### 自定义测试
```bash
# 自定义文件大小和并发级别（默认自动清理）
python3 scripts/disk_performance_test.py \
    --file-sizes 1 10 50 100 \
    --concurrent-levels 1 5 10 20 \
    --output custom_report.json

# 保留测试文件不清理
python3 scripts/disk_performance_test.py \
    --file-sizes 1 10 50 100 \
    --concurrent-levels 1 5 10 20 \
    --output custom_report.json \
    --no-cleanup
```

### 参数说明
- `--file-sizes`: 测试文件大小列表 (MB)
- `--concurrent-levels`: 并发操作数列表
- `--output`: 输出报告文件名
- `--no-cleanup`: 测试完成后不清理临时文件（默认会自动清理）
"""

import os
import sys
import time
import json
import asyncio
import logging
import argparse
import tempfile
import statistics
from typing import Dict, List, Tuple, Optional
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, asdict
import psutil

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings
from app.services.storage_factory import StorageFactory
from app.core.exceptions import StorageError

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class TestResult:
    """测试结果数据类"""
    test_name: str
    file_size_mb: float
    duration_seconds: float
    throughput_mbps: float
    success: bool
    error_message: Optional[str] = None
    concurrent_operations: int = 1

@dataclass
class PerformanceReport:
    """性能测试报告"""
    test_time: str
    system_info: Dict
    local_storage_results: List[TestResult]
    minio_results: List[TestResult]
    summary: Dict

class DiskPerformanceTester:
    """硬盘存储性能测试器"""
    
    def __init__(self, test_dir: str = "/tmp/disk_perf_test"):
        self.test_dir = Path(test_dir)
        self.test_dir.mkdir(exist_ok=True)
        
        # 初始化存储提供者
        self.minio_storage = None
        
        try:
            if settings.STORAGE_PROVIDER == "minio":
                self.minio_storage = StorageFactory.create_storage(settings)
                logger.info("MinIO存储提供者初始化成功")
        except Exception as e:
            logger.warning(f"MinIO存储提供者初始化失败: {e}")
    
    def get_system_info(self) -> Dict:
        """获取系统信息"""
        return {
            "cpu_count": psutil.cpu_count(),
            "memory_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
            "disk_usage": {
                mount.mountpoint: {
                    "total_gb": round(psutil.disk_usage(mount.mountpoint).total / (1024**3), 2),
                    "free_gb": round(psutil.disk_usage(mount.mountpoint).free / (1024**3), 2),
                    "used_percent": psutil.disk_usage(mount.mountpoint).percent
                }
                for mount in psutil.disk_partitions()
            },
            "python_version": sys.version,
            "platform": os.uname().sysname
        }
    
    def generate_test_data(self, size_mb: int) -> bytes:
        """生成测试数据"""
        size_bytes = size_mb * 1024 * 1024
        # 生成随机数据
        return os.urandom(size_bytes)
    
    def test_local_write_performance(self, file_size_mb: int, concurrent_ops: int = 1) -> List[TestResult]:
        """测试本地写入性能"""
        results = []
        test_data = self.generate_test_data(file_size_mb)
        
        def write_file(file_index: int) -> TestResult:
            start_time = time.time()
            try:
                test_file = self.test_dir / f"local_test_{file_index}_{file_size_mb}mb.bin"
                with open(test_file, 'wb') as f:
                    f.write(test_data)
                
                duration = time.time() - start_time
                throughput = (file_size_mb / duration) if duration > 0 else 0
                
                return TestResult(
                    test_name=f"本地写入_{file_size_mb}MB",
                    file_size_mb=file_size_mb,
                    duration_seconds=duration,
                    throughput_mbps=throughput,
                    success=True,
                    concurrent_operations=concurrent_ops
                )
            except Exception as e:
                return TestResult(
                    test_name=f"本地写入_{file_size_mb}MB",
                    file_size_mb=file_size_mb,
                    duration_seconds=time.time() - start_time,
                    throughput_mbps=0,
                    success=False,
                    error_message=str(e),
                    concurrent_operations=concurrent_ops
                )
        
        # 并发测试
        with ThreadPoolExecutor(max_workers=concurrent_ops) as executor:
            futures = [executor.submit(write_file, i) for i in range(concurrent_ops)]
            for future in as_completed(futures):
                results.append(future.result())
        
        return results
    
    def test_local_read_performance(self, file_size_mb: int, concurrent_ops: int = 1) -> List[TestResult]:
        """测试本地读取性能"""
        results = []
        
        # 先创建测试文件
        test_files = []
        test_data = self.generate_test_data(file_size_mb)
        for i in range(concurrent_ops):
            test_file = self.test_dir / f"local_read_test_{i}_{file_size_mb}mb.bin"
            with open(test_file, 'wb') as f:
                f.write(test_data)
            test_files.append(test_file)
        
        def read_file(file_path: Path) -> TestResult:
            start_time = time.time()
            try:
                with open(file_path, 'rb') as f:
                    data = f.read()
                
                duration = time.time() - start_time
                throughput = (file_size_mb / duration) if duration > 0 else 0
                
                return TestResult(
                    test_name=f"本地读取_{file_size_mb}MB",
                    file_size_mb=file_size_mb,
                    duration_seconds=duration,
                    throughput_mbps=throughput,
                    success=True,
                    concurrent_operations=concurrent_ops
                )
            except Exception as e:
                return TestResult(
                    test_name=f"本地读取_{file_size_mb}MB",
                    file_size_mb=file_size_mb,
                    duration_seconds=time.time() - start_time,
                    throughput_mbps=0,
                    success=False,
                    error_message=str(e),
                    concurrent_operations=concurrent_ops
                )
        
        # 并发测试
        with ThreadPoolExecutor(max_workers=concurrent_ops) as executor:
            futures = [executor.submit(read_file, file_path) for file_path in test_files]
            for future in as_completed(futures):
                results.append(future.result())
        
        return results
    
    def test_minio_performance(self, file_size_mb: int, concurrent_ops: int = 1) -> List[TestResult]:
        """测试MinIO存储性能"""
        if not self.minio_storage:
            return [TestResult(
                test_name=f"MinIO测试_{file_size_mb}MB",
                file_size_mb=file_size_mb,
                duration_seconds=0,
                throughput_mbps=0,
                success=False,
                error_message="MinIO存储提供者未初始化",
                concurrent_operations=concurrent_ops
            )]
        
        results = []
        test_data = self.generate_test_data(file_size_mb)
        
        def upload_file(file_index: int) -> TestResult:
            start_time = time.time()
            try:
                object_name = f"perf_test/minio_test_{file_index}_{file_size_mb}mb.bin"
                
                # 添加重试机制和连接池管理
                max_retries = 3
                for attempt in range(max_retries):
                    try:
                        url = self.minio_storage.upload_data(test_data, object_name)
                        break
                    except Exception as e:
                        if attempt == max_retries - 1:
                            raise e
                        time.sleep(0.1)  # 短暂等待后重试
                
                duration = time.time() - start_time
                throughput = (file_size_mb / duration) if duration > 0 else 0
                
                return TestResult(
                    test_name=f"MinIO上传_{file_size_mb}MB",
                    file_size_mb=file_size_mb,
                    duration_seconds=duration,
                    throughput_mbps=throughput,
                    success=True,
                    concurrent_operations=concurrent_ops
                )
            except Exception as e:
                return TestResult(
                    test_name=f"MinIO上传_{file_size_mb}MB",
                    file_size_mb=file_size_mb,
                    duration_seconds=time.time() - start_time,
                    throughput_mbps=0,
                    success=False,
                    error_message=str(e),
                    concurrent_operations=concurrent_ops
                )
        
        # 限制并发数以避免连接池问题
        max_concurrent = min(concurrent_ops, 5)  # 限制最大并发数为5
        if concurrent_ops > 5:
            logger.warning(f"MinIO并发数从{concurrent_ops}限制为{max_concurrent}以避免连接池问题")
        
        # 并发测试
        with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
            futures = [executor.submit(upload_file, i) for i in range(concurrent_ops)]
            for future in as_completed(futures):
                results.append(future.result())
        
        return results
    
    def run_comprehensive_test(self, file_sizes: List[int] = [1, 10, 100], 
                             concurrent_levels: List[int] = [1, 5, 10]) -> PerformanceReport:
        """运行综合性能测试"""
        logger.info("开始综合性能测试...")
        
        local_results = []
        minio_results = []
        
        for file_size in file_sizes:
            logger.info(f"测试文件大小: {file_size}MB")
            
            for concurrent_ops in concurrent_levels:
                logger.info(f"  并发操作数: {concurrent_ops}")
                
                # 本地存储测试
                logger.info("    测试本地写入性能...")
                local_results.extend(self.test_local_write_performance(file_size, concurrent_ops))
                
                logger.info("    测试本地读取性能...")
                local_results.extend(self.test_local_read_performance(file_size, concurrent_ops))
                
                # MinIO测试
                logger.info("    测试MinIO性能...")
                minio_results.extend(self.test_minio_performance(file_size, concurrent_ops))
        
        # 生成汇总报告
        summary = self.generate_summary(local_results, minio_results)
        
        return PerformanceReport(
            test_time=time.strftime("%Y-%m-%d %H:%M:%S"),
            system_info=self.get_system_info(),
            local_storage_results=local_results,
            minio_results=minio_results,
            summary=summary
        )
    
    def generate_summary(self, local_results: List[TestResult], 
                        minio_results: List[TestResult]) -> Dict:
        """生成测试汇总"""
        def calculate_stats(results: List[TestResult]) -> Dict:
            if not results:
                return {"count": 0, "avg_throughput": 0, "max_throughput": 0, "min_throughput": 0}
            
            successful_results = [r for r in results if r.success]
            if not successful_results:
                return {"count": len(results), "avg_throughput": 0, "max_throughput": 0, "min_throughput": 0}
            
            throughputs = [r.throughput_mbps for r in successful_results]
            return {
                "count": len(results),
                "success_count": len(successful_results),
                "avg_throughput": round(statistics.mean(throughputs), 2),
                "max_throughput": round(max(throughputs), 2),
                "min_throughput": round(min(throughputs), 2),
                "median_throughput": round(statistics.median(throughputs), 2)
            }
        
        return {
            "local_storage": calculate_stats(local_results),
            "minio": calculate_stats(minio_results)
        }
    
    def cleanup_test_files(self):
        """清理测试文件"""
        try:
            import shutil
            if self.test_dir.exists():
                shutil.rmtree(self.test_dir)
                logger.info("测试文件清理完成")
        except Exception as e:
            logger.warning(f"清理测试文件失败: {e}")
    
    def cleanup_connections(self):
        """清理连接池"""
        try:
            if self.minio_storage and hasattr(self.minio_storage, 'client'):
                # 清理MinIO连接池
                if hasattr(self.minio_storage.client, '_http'):
                    self.minio_storage.client._http.close()
                logger.info("MinIO连接池清理完成")
        except Exception as e:
            logger.warning(f"清理连接池失败: {e}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="硬盘存储性能测试工具")
    parser.add_argument("--file-sizes", nargs="+", type=int, default=[1, 10, 100],
                       help="测试文件大小(MB)，默认: 1 10 100")
    parser.add_argument("--concurrent-levels", nargs="+", type=int, default=[1, 5, 10],
                       help="并发级别，默认: 1 5 10")
    parser.add_argument("--output", "-o", default="disk_performance_report.json",
                       help="输出报告文件名")
    parser.add_argument("--no-cleanup", action="store_true",
                       help="测试完成后不清理测试文件")
    
    args = parser.parse_args()
    
    # 创建测试器
    tester = DiskPerformanceTester()
    
    try:
        # 运行测试
        report = tester.run_comprehensive_test(args.file_sizes, args.concurrent_levels)
        
        # 保存报告
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(asdict(report), f, ensure_ascii=False, indent=2)
        
        # 打印汇总
        print("\n" + "="*60)
        print("硬盘存储性能测试报告")
        print("="*60)
        print(f"测试时间: {report.test_time}")
        print(f"系统信息: {report.system_info['platform']} - {report.system_info['cpu_count']}核CPU - {report.system_info['memory_total_gb']}GB内存")
        print("\n性能汇总:")
        
        for storage_type, stats in report.summary.items():
            print(f"\n{storage_type.upper()}:")
            print(f"  测试次数: {stats['count']}")
            print(f"  成功次数: {stats['success_count']}")
            if stats['success_count'] > 0:
                print(f"  平均吞吐量: {stats['avg_throughput']} MB/s")
                print(f"  最大吞吐量: {stats['max_throughput']} MB/s")
                print(f"  最小吞吐量: {stats['min_throughput']} MB/s")
                print(f"  中位数吞吐量: {stats['median_throughput']} MB/s")
        
        print(f"\n详细报告已保存到: {args.output}")
        
    except KeyboardInterrupt:
        logger.info("测试被用户中断")
    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
    finally:
        # 清理连接池
        tester.cleanup_connections()
        # 默认清理测试文件，除非指定了 --no-cleanup
        if not args.no_cleanup:
            tester.cleanup_test_files()

if __name__ == "__main__":
    main()

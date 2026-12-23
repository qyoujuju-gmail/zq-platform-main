/** 社区版桩：多数据库连接管理已移除 */

export interface DatabaseConnectionSimple {
  code: string;
  name: string;
}

export async function getAllDatabaseConnectionApi() {
  return [] as DatabaseConnectionSimple[];
}

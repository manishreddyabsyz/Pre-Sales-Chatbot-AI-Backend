set connstr="Data Source=localhost,1433;Initial Catalog=TestDb;Integrated Security=False;User ID=sa;Password=Secret123!@#;Connect Timeout=30;Encrypt=False;TrustServerCertificate=True;ApplicationIntent=ReadWrite;MultiSubnetFailover=False;MultipleActiveResultSets=True;"

dotnet ef database update -p ../src/Persistence.EfCore.Migrations/ -s ../src/Persistence.EfCore.Migrations/ --connection %connstr%

pause
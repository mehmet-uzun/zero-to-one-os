// Repository template for .NET 8+ (infrastructure layer): a Dapper implementation for
// read-heavy hot paths and an EF Core implementation for rich models. Keep one per entity
// unless both are genuinely needed. SQL below uses SQL Server syntax (OFFSET ... FETCH);
// adapt paging and the unique-violation check to the target engine.

using System.Data;
using Dapper;
using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;

namespace Acme.Catalog.Infrastructure.Data;

public interface IProductRepository
{
    Task<Product?> GetByIdAsync(string id, CancellationToken ct = default);
    Task<(IReadOnlyList<Product> Items, int TotalCount)> SearchAsync(ProductSearchRequest request, CancellationToken ct = default);
    Task<Product> CreateAsync(Product product, CancellationToken ct = default);
    Task<Product> UpdateAsync(Product product, CancellationToken ct = default);
    Task DeleteAsync(string id, CancellationToken ct = default);
    Task<IReadOnlyList<Product>> GetByIdsAsync(IEnumerable<string> ids, CancellationToken ct = default);
}

public sealed class DapperProductRepository(IDbConnection connection) : IProductRepository
{
    private const string Columns = "Id, Name, Sku, Price, CategoryId, Stock, CreatedAt, UpdatedAt";

    public Task<Product?> GetByIdAsync(string id, CancellationToken ct = default) =>
        connection.QueryFirstOrDefaultAsync<Product>(new CommandDefinition(
            $"SELECT {Columns} FROM Products WHERE Id = @Id AND IsDeleted = 0",
            new { Id = id }, cancellationToken: ct));

    public async Task<(IReadOnlyList<Product> Items, int TotalCount)> SearchAsync(
        ProductSearchRequest request, CancellationToken ct = default)
    {
        // Dynamic WHERE from fixed fragments only; every user value is a parameter.
        var where = new List<string> { "IsDeleted = 0" };
        var p = new DynamicParameters();

        if (!string.IsNullOrWhiteSpace(request.SearchTerm))
        {
            where.Add("(Name LIKE @Term OR Sku LIKE @Term)");
            p.Add("Term", $"%{request.SearchTerm}%");   // escape %, _ and [ in the term if users may type them
        }
        if (request.CategoryId is not null) { where.Add("CategoryId = @CategoryId"); p.Add("CategoryId", request.CategoryId); }
        if (request.MinPrice is not null) { where.Add("Price >= @MinPrice"); p.Add("MinPrice", request.MinPrice); }
        if (request.MaxPrice is not null) { where.Add("Price <= @MaxPrice"); p.Add("MaxPrice", request.MaxPrice); }

        var page = request.Page ?? 1;
        var pageSize = request.PageSize ?? 50;
        p.Add("Offset", (page - 1) * pageSize);
        p.Add("PageSize", pageSize);

        var clause = string.Join(" AND ", where);
        var sql = $"""
            SELECT COUNT(*) FROM Products WHERE {clause};
            SELECT {Columns} FROM Products WHERE {clause}
            ORDER BY Name, Id
            OFFSET @Offset ROWS FETCH NEXT @PageSize ROWS ONLY;
            """;

        using var multi = await connection.QueryMultipleAsync(new CommandDefinition(sql, p, cancellationToken: ct));
        var total = await multi.ReadSingleAsync<int>();
        var items = (await multi.ReadAsync<Product>()).ToList();
        return (items, total);
    }

    public async Task<Product> CreateAsync(Product product, CancellationToken ct = default)
    {
        const string sql = $"""
            INSERT INTO Products (Id, Name, Sku, Price, CategoryId, Stock, CreatedAt, IsDeleted)
            VALUES (@Id, @Name, @Sku, @Price, @CategoryId, @Stock, @CreatedAt, 0);
            SELECT {Columns} FROM Products WHERE Id = @Id;
            """;
        try
        {
            return await connection.QuerySingleAsync<Product>(new CommandDefinition(sql, product, cancellationToken: ct));
        }
        catch (SqlException ex) when (ex.Number is 2601 or 2627)   // SQL Server unique violations
        {
            throw new DuplicateKeyException($"Duplicate SKU '{product.Sku}'", ex);
        }
    }

    public Task<Product> UpdateAsync(Product product, CancellationToken ct = default)
    {
        const string sql = $"""
            UPDATE Products
            SET Name = @Name, Sku = @Sku, Price = @Price, CategoryId = @CategoryId,
                Stock = @Stock, UpdatedAt = @UpdatedAt
            WHERE Id = @Id AND IsDeleted = 0;
            SELECT {Columns} FROM Products WHERE Id = @Id;
            """;
        return connection.QuerySingleAsync<Product>(new CommandDefinition(sql, product, cancellationToken: ct));
    }

    public Task DeleteAsync(string id, CancellationToken ct = default) =>
        connection.ExecuteAsync(new CommandDefinition(
            "UPDATE Products SET IsDeleted = 1, UpdatedAt = @Now WHERE Id = @Id",
            new { Id = id, Now = DateTime.UtcNow }, cancellationToken: ct));

    public async Task<IReadOnlyList<Product>> GetByIdsAsync(IEnumerable<string> ids, CancellationToken ct = default)
    {
        var list = ids.ToList();
        if (list.Count == 0) return Array.Empty<Product>();
        var rows = await connection.QueryAsync<Product>(new CommandDefinition(
            $"SELECT {Columns} FROM Products WHERE Id IN @Ids AND IsDeleted = 0",
            new { Ids = list }, cancellationToken: ct));
        return rows.ToList();
    }
}

public sealed class EfCoreProductRepository(AppDbContext db) : IProductRepository
{
    public Task<Product?> GetByIdAsync(string id, CancellationToken ct = default) =>
        db.Products.AsNoTracking().FirstOrDefaultAsync(p => p.Id == id, ct);

    public async Task<(IReadOnlyList<Product> Items, int TotalCount)> SearchAsync(
        ProductSearchRequest request, CancellationToken ct = default)
    {
        var query = db.Products.AsNoTracking();
        if (!string.IsNullOrWhiteSpace(request.SearchTerm))
            query = query.Where(p => EF.Functions.Like(p.Name, $"%{request.SearchTerm}%")
                                  || EF.Functions.Like(p.Sku, $"%{request.SearchTerm}%"));
        if (request.CategoryId is not null) query = query.Where(p => p.CategoryId == request.CategoryId);
        if (request.MinPrice is not null) query = query.Where(p => p.Price >= request.MinPrice);
        if (request.MaxPrice is not null) query = query.Where(p => p.Price <= request.MaxPrice);

        var total = await query.CountAsync(ct);
        var page = request.Page ?? 1;
        var pageSize = request.PageSize ?? 50;
        var items = await query.OrderBy(p => p.Name).ThenBy(p => p.Id)
            .Skip((page - 1) * pageSize).Take(pageSize).ToListAsync(ct);
        return (items, total);
    }

    public async Task<Product> CreateAsync(Product product, CancellationToken ct = default)
    {
        db.Products.Add(product);
        try
        {
            await db.SaveChangesAsync(ct);
        }
        catch (DbUpdateException ex) when (ex.InnerException is SqlException { Number: 2601 or 2627 })
        {
            throw new DuplicateKeyException($"Duplicate SKU '{product.Sku}'", ex);
        }
        return product;
    }

    public async Task<Product> UpdateAsync(Product product, CancellationToken ct = default)
    {
        db.Products.Update(product);
        await db.SaveChangesAsync(ct);
        return product;
    }

    public async Task DeleteAsync(string id, CancellationToken ct = default)
    {
        var product = await db.Products.FindAsync([id], ct);
        if (product is null) return;
        product.IsDeleted = true;
        product.UpdatedAt = DateTime.UtcNow;
        await db.SaveChangesAsync(ct);
    }

    public async Task<IReadOnlyList<Product>> GetByIdsAsync(IEnumerable<string> ids, CancellationToken ct = default)
    {
        var list = ids.ToList();
        if (list.Count == 0) return Array.Empty<Product>();
        return await db.Products.AsNoTracking().Where(p => list.Contains(p.Id)).ToListAsync(ct);
    }
}

// The DbContext is owned by the DI container (scoped); repositories never dispose it.
public sealed class AppDbContext(DbContextOptions<AppDbContext> options) : DbContext(options)
{
    public DbSet<Product> Products => Set<Product>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.ApplyConfigurationsFromAssembly(typeof(AppDbContext).Assembly);
        modelBuilder.Entity<Product>().HasQueryFilter(p => !p.IsDeleted);   // soft delete
    }
}

public sealed class ProductConfiguration : IEntityTypeConfiguration<Product>
{
    public void Configure(EntityTypeBuilder<Product> builder)
    {
        builder.ToTable("Products");
        builder.HasKey(p => p.Id);
        builder.Property(p => p.Id).HasMaxLength(40);
        builder.Property(p => p.Name).HasMaxLength(200).IsRequired();
        builder.Property(p => p.Sku).HasMaxLength(50).IsRequired();
        builder.Property(p => p.Price).HasPrecision(18, 2);
        builder.HasIndex(p => p.Sku).IsUnique();
        builder.HasIndex(p => new { p.CategoryId, p.Name });
    }
}

public sealed class Product
{
    public string Id { get; set; } = string.Empty;
    public string Name { get; set; } = string.Empty;
    public string Sku { get; set; } = string.Empty;
    public decimal Price { get; set; }
    public int CategoryId { get; set; }
    public int Stock { get; set; }
    public bool IsDeleted { get; set; }
    public DateTime CreatedAt { get; set; }
    public DateTime? UpdatedAt { get; set; }
}

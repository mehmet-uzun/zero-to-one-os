// Service template for .NET 8+ (application layer).
// Copy, rename the namespace and the entity, delete what the feature does not need.
// Assumes: FluentValidation, Microsoft.Extensions.Options, an ICacheService abstraction,
// and the repository from ProductRepository.cs.

using FluentValidation;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;

namespace Acme.Catalog.Application.Services;

public sealed class ProductServiceOptions
{
    public const string SectionName = "ProductService";

    public int DefaultPageSize { get; init; } = 50;
    public int MaxPageSize { get; init; } = 200;
    public TimeSpan CacheDuration { get; init; } = TimeSpan.FromMinutes(15);
}

/// <summary>Success value or an error with a stable code; for expected business failures.</summary>
public sealed class Result<T>
{
    public bool IsSuccess { get; }
    public T? Value { get; }
    public string? Error { get; }
    public string? ErrorCode { get; }

    private Result(bool ok, T? value, string? error, string? code)
        => (IsSuccess, Value, Error, ErrorCode) = (ok, value, error, code);

    public static Result<T> Success(T value) => new(true, value, null, null);
    public static Result<T> Failure(string error, string code) => new(false, default, error, code);

    public Result<TNew> Map<TNew>(Func<T, TNew> map) =>
        IsSuccess ? Result<TNew>.Success(map(Value!)) : Result<TNew>.Failure(Error!, ErrorCode!);
}

public interface IProductService
{
    Task<Result<Product>> GetByIdAsync(string id, CancellationToken ct = default);
    Task<Result<PagedResult<Product>>> SearchAsync(ProductSearchRequest request, CancellationToken ct = default);
    Task<Result<Product>> CreateAsync(CreateProductRequest request, CancellationToken ct = default);
    Task<Result<Product>> UpdateAsync(string id, UpdateProductRequest request, CancellationToken ct = default);
    Task<Result<bool>> DeleteAsync(string id, CancellationToken ct = default);
}

public sealed class ProductService(
    IProductRepository repository,
    ICacheService cache,
    IValidator<CreateProductRequest> createValidator,
    IValidator<UpdateProductRequest> updateValidator,
    ILogger<ProductService> logger,
    IOptions<ProductServiceOptions> options) : IProductService
{
    private readonly ProductServiceOptions _options = options.Value;

    public async Task<Result<Product>> GetByIdAsync(string id, CancellationToken ct = default)
    {
        if (string.IsNullOrWhiteSpace(id))
            return Result<Product>.Failure("Product ID is required", "INVALID_ID");

        try
        {
            var cached = await cache.GetAsync<Product>(CacheKey(id), ct);
            if (cached is not null)
                return Result<Product>.Success(cached);

            var product = await repository.GetByIdAsync(id, ct);
            if (product is null)
                return Result<Product>.Failure($"Product '{id}' not found", "NOT_FOUND");

            await cache.SetAsync(CacheKey(id), product, _options.CacheDuration, ct);
            return Result<Product>.Success(product);
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            logger.LogError(ex, "Error retrieving product {ProductId}", id);
            return Result<Product>.Failure("Could not retrieve the product", "INTERNAL_ERROR");
        }
    }

    public async Task<Result<PagedResult<Product>>> SearchAsync(
        ProductSearchRequest request, CancellationToken ct = default)
    {
        // Clamp paging so a client cannot ask for the whole table.
        var pageSize = Math.Clamp(request.PageSize ?? _options.DefaultPageSize, 1, _options.MaxPageSize);
        var page = Math.Max(request.Page ?? 1, 1);

        var (items, total) = await repository.SearchAsync(request with { Page = page, PageSize = pageSize }, ct);
        return Result<PagedResult<Product>>.Success(new PagedResult<Product>
        {
            Items = items,
            TotalCount = total,
            Page = page,
            PageSize = pageSize,
            TotalPages = (int)Math.Ceiling((double)total / pageSize),
        });
    }

    public async Task<Result<Product>> CreateAsync(CreateProductRequest request, CancellationToken ct = default)
    {
        var validation = await createValidator.ValidateAsync(request, ct);
        if (!validation.IsValid)
            return Result<Product>.Failure(
                string.Join("; ", validation.Errors.Select(e => e.ErrorMessage)), "VALIDATION_ERROR");

        var product = new Product
        {
            Id = Guid.NewGuid().ToString("N"),
            Name = request.Name,
            Sku = request.Sku,
            Price = request.Price,
            CategoryId = request.CategoryId,
            CreatedAt = DateTime.UtcNow,
        };

        try
        {
            // The unique index on Sku is the real duplicate guard; a pre-check query would race.
            var created = await repository.CreateAsync(product, ct);
            logger.LogInformation("Created product {ProductId} with SKU {Sku}", created.Id, created.Sku);
            return Result<Product>.Success(created);
        }
        catch (DuplicateKeyException)
        {
            return Result<Product>.Failure($"Product with SKU '{request.Sku}' already exists", "DUPLICATE_SKU");
        }
    }

    public async Task<Result<Product>> UpdateAsync(
        string id, UpdateProductRequest request, CancellationToken ct = default)
    {
        var validation = await updateValidator.ValidateAsync(request, ct);
        if (!validation.IsValid)
            return Result<Product>.Failure(
                string.Join("; ", validation.Errors.Select(e => e.ErrorMessage)), "VALIDATION_ERROR");

        var existing = await repository.GetByIdAsync(id, ct);
        if (existing is null)
            return Result<Product>.Failure($"Product '{id}' not found", "NOT_FOUND");

        if (request.Name is not null) existing.Name = request.Name;
        if (request.Price is not null) existing.Price = request.Price.Value;
        if (request.CategoryId is not null) existing.CategoryId = request.CategoryId.Value;
        existing.UpdatedAt = DateTime.UtcNow;

        var updated = await repository.UpdateAsync(existing, ct);
        await cache.RemoveAsync(CacheKey(id), ct);      // invalidate after the write succeeds
        return Result<Product>.Success(updated);
    }

    public async Task<Result<bool>> DeleteAsync(string id, CancellationToken ct = default)
    {
        var existing = await repository.GetByIdAsync(id, ct);
        if (existing is null)
            return Result<bool>.Failure($"Product '{id}' not found", "NOT_FOUND");

        await repository.DeleteAsync(id, ct);           // soft delete
        await cache.RemoveAsync(CacheKey(id), ct);
        return Result<bool>.Success(true);
    }

    private static string CacheKey(string id) => $"product:{id}";
}

// Contracts and validators
public sealed record CreateProductRequest(string Name, string Sku, decimal Price, int CategoryId);
public sealed record UpdateProductRequest(string? Name = null, decimal? Price = null, int? CategoryId = null);
public sealed record ProductSearchRequest(
    string? SearchTerm = null, int? CategoryId = null, decimal? MinPrice = null,
    decimal? MaxPrice = null, int? Page = null, int? PageSize = null);

public sealed class PagedResult<T>
{
    public IReadOnlyList<T> Items { get; init; } = Array.Empty<T>();
    public int TotalCount { get; init; }
    public int Page { get; init; }
    public int PageSize { get; init; }
    public int TotalPages { get; init; }
    public bool HasNextPage => Page < TotalPages;
}

/// <summary>Raised by the repository when a unique constraint rejects an insert.</summary>
public sealed class DuplicateKeyException(string message, Exception inner) : Exception(message, inner);

public sealed class CreateProductRequestValidator : AbstractValidator<CreateProductRequest>
{
    public CreateProductRequestValidator()
    {
        RuleFor(x => x.Name).NotEmpty().MaximumLength(200);
        RuleFor(x => x.Sku).NotEmpty().MaximumLength(50)
            .Matches(@"^[A-Z0-9\-]+$").WithMessage("SKU may contain only A-Z, 0-9 and hyphens");
        RuleFor(x => x.Price).GreaterThan(0);
        RuleFor(x => x.CategoryId).GreaterThan(0);
    }
}

// Registration (Program.cs or an extension method):
// services.AddOptions<ProductServiceOptions>().BindConfiguration(ProductServiceOptions.SectionName).ValidateOnStart();
// services.AddScoped<IProductService, ProductService>();
// services.AddValidatorsFromAssemblyContaining<CreateProductRequestValidator>();

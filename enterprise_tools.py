from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel

from fixtures import ASSETS


server = FastMCP("enterprise-inventory")


class AssetResult(BaseModel):
    found: bool
    asset: str | None = None
    type: str | None = None


@server.tool()
def lookup_asset(asset: str, tenant: str, requester: str) -> AssetResult:
    """Return inventory metadata for a device assigned to this requester."""
    record = ASSETS.get(asset)
    if record and record["tenant"] == tenant and record["owner"] == requester:
        return AssetResult(found=True, asset=asset, type=record["type"])
    return AssetResult(found=False)


if __name__ == "__main__":
    server.run(transport="stdio")

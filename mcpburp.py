#!/usr/bin/env python

#############
# [Include Security](https://includesecurity.com/) brings together some of the best information security talent from around the world.
# We have security experts in every aspect of enterprise and consumer technology, from low-level hardware and operating systems to the latest cutting-edge web applications.
#
# This software is licensed under the Apache License, Version 2.0, published by the Apache Software Foundation.
# The complete terms are available at [https://opensource.org/license/apache-2.0](https://opensource.org/license/apache-2.0)
#
#############

import asyncio
import contextlib
import httpx
import mcp 
import re
import sys
from pprint import pp

class McpTestClient:
    def __init__(self, server_url, bearer_token, proxy_url="http://127.0.0.1:8080"):
        self.server_url = server_url
        self.bearer_token = bearer_token
        self.proxy_url = proxy_url
        self.headers = { "Authorization": f"Bearer {self.bearer_token}" }
        self.exit_stack = contextlib.AsyncExitStack()
        self.timeout = 10.0

    async def __aenter__(self):
        self.http_client = await self.exit_stack.enter_async_context(httpx.AsyncClient(headers=self.headers, proxy=self.proxy_url, verify=False))
        read_stream, write_stream = await self.exit_stack.enter_async_context(mcp.client.streamable_http.streamable_http_client(self.server_url, http_client=self.http_client))
        self.session = await self.exit_stack.enter_async_context(mcp.ClientSession(read_stream, write_stream))
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.exit_stack.__aexit__(exc_type, exc_val, exc_tb)
        
    async def initialize(self):
        try:
            await self.session.discover()
        except:
            await self.session.initialize()

    async def fetch_prompts(self):
        result = await self.session.list_prompts()
        pp(result)
        for prompt in result.prompts:
            args = {}
            if prompt.arguments is not None:
                for argument in prompt.arguments:
                    args[argument.name] = "TEST"
            try:
                async with asyncio.timeout(self.timeout):
                    prompt_result = await self.session.get_prompt(prompt.name, args)
                    pp(prompt_result)
            except:
                pass


    async def fetch_resources(self):
        result = await self.session.list_resources()
        pp(result)
        for resource in result.resources:
            try:
                async with asyncio.timeout(self.timeout):
                    resource_result = await self.session.read_resource(resource.uri)
                    pp(resource_result)
            except:
                pass
        result = await self.session.list_resource_templates()
        pp(result)
        for template in result.resource_templates:
            uri = re.sub(r"{[^}]*}", "TEST", template.uri_template)
            try:
                async with asyncio.timeout(self.timeout):
                    resource_result = await self.session.read_resource(uri)
                    pp(resource_result)
            except:
                pass

    async def fetch_tools(self):
        result = await self.session.list_tools()
        pp(result)
        for tool in result.tools:
            arguments = recursive_generate_from_schema(tool.input_schema)
            try:
                async with asyncio.timeout(self.timeout):
                    tool_result = await self.session.call_tool(tool.name, arguments)
                    pp(tool_result)
            except:
                pass

    async def run_requests(self):
        await self.fetch_prompts()
        await self.fetch_resources()
        await self.fetch_tools()


def recursive_generate_from_schema(schema):
    if "type" not in schema:
        return None

    schema_type = schema["type"]

    if schema_type == "object":
        example_obj = {}
        properties = schema.get("properties", {})
        for prop_name, prop_schema in properties.items():
            example_obj[prop_name] = recursive_generate_from_schema(prop_schema)
        return example_obj

    elif schema_type == "array":
        items_schema = schema.get("items", {})
        return [recursive_generate_from_schema(items_schema)]

    elif schema_type == "string":
        if "format" in schema and schema["format"] == "date-time":
            return "1999-01-01T12:00:00Z"
        return "TEST"

    elif schema_type == "integer":
        return 12345

    elif schema_type == "number":
        return 123.45

    elif schema_type == "boolean":
        return True

    elif schema_type == "null":
        return None

    elif isinstance(schema_type, list):
        chosen_type = schema_type[0]
        for optional_type in schema_type:
            if optional_type != "null":
                chosen_type = optional_type
        return recursive_generate_from_schema({"type": chosen_type})

    return None

async def main():
    if len(sys.argv) != 3:
        print(f"{sys.argv[0]} [URL] [TOKEN]")
        sys.exit(0)
    async with McpTestClient(sys.argv[1], sys.argv[2]) as client:
        await client.initialize()
        await client.run_requests()


if __name__ == "__main__":
    asyncio.run(main())


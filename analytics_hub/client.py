from google.cloud import bigquery_analyticshub_v1
from google.cloud.bigquery_analyticshub_v1.types import DataExchange, DiscoveryType
from google.api_core.exceptions import AlreadyExists, NotFound
from google.protobuf.field_mask_pb2 import FieldMask
from typing import Optional
from loguru import logger


class AnalyticsHubAsyncClient:
    """
    Code adapted from: https://github.com/googleapis/google-cloud-python/tree/main/packages/google-cloud-bigquery-analyticshub
    and https://docs.cloud.google.com/python/docs/reference/analyticshub/latest/google.cloud.bigquery_data_exchange_v1beta1.services.analytics_hub_service.AnalyticsHubServiceAsyncClient
    """

    _client = None

    @property
    def client(
        self,
    ):
        """
        Async client needs to be instanciated on the same event loop, so it is required to create
        a singleton during execution time instead of complication time.

        Property allows to use method class as if they were attributes.
        """
        if not self._client:
            self._client = bigquery_analyticshub_v1.AnalyticsHubServiceAsyncClient()
            logger.debug("Async BigQuery Analytics Hub Client created successfully")

        return self._client

    async def list_data_exchanges(
        self, project_id: str, location: str
    ) -> list[DataExchange]:
        """
        List all the data exchanges created in a project, under a specific location (GCP Region)
        It is required to have the permission: analyticshub.dataExchanges.list

        Args:
            project_id: str -> GCP project id where the data exchange is hosted
            location: str -> GCP region where the data exchange is hosted

        Return:
            list[DataExchange]
        """
        logger.info(f"Listing data exchanges from {project_id = } in {location =}")
        parent = f"projects/{project_id}/locations/{location}"

        # Initialize request argument(s)
        request = bigquery_analyticshub_v1.ListDataExchangesRequest(
            parent=parent,
        )

        try:
            page_result = await self.client.list_data_exchanges(request=request)
            logger.info("Data exchanges retrieved successfully")

            data_exchanges = []
            async for data_exchange in page_result:
                data_exchanges.append(data_exchange)

            return data_exchanges

        except Exception as e:
            logger.error(
                f"There was an error listing data exchanges from {project_id =} in {location =}. {e}"
            )
            raise

    async def get_data_exchange(
        self, project_id: str, location: str, data_exchange_id: str
    ) -> Optional[DataExchange]:
        """
        Return a DataExchange object. Useful to know whether a data exchange is public or private.

        If a data exchange is public, it can be queried without extra permission. If private, it is required the
        roles/analyticshub.subscriber permission

        Args:
            project_id: str
            location: str
            data_exchange_id: str

        Return: DataExchange if found
        """
        # Initialize request argument(s)
        name = f"projects/{project_id}/locations/{location}/dataExchanges/{data_exchange_id}"
        logger.info(f"Getting data exchange: {name}")

        request = bigquery_analyticshub_v1.GetDataExchangeRequest(
            name=name,
        )

        try:
            data_exchange = await self.client.get_data_exchange(request=request)
            logger.info("data exchange retrieved successfully")

            return data_exchange

        except NotFound:
            logger.warning(
                f"The data exchange {data_exchange_id} was not found in {project_id =} and {location =}"
            )
            return

        except Exception:
            logger.error(
                f"There was an error getting the data exchange {data_exchange_id} from {project_id =} in {location =}"
            )
            raise

    async def create_data_exchange(
        self,
        project_id: str,
        location: str,
        data_exchange_id: str,
        display_name: str,
        description: Optional[str] = None,
        primary_contact: Optional[str] = None,
        documentation: Optional[str] = None,
        discovery_type: DiscoveryType = DiscoveryType.DISCOVERY_TYPE_PRIVATE,
    ) -> DataExchange:
        """
        Create a data exchange. This do not create or link any shared dataset. It only creates the data exchange container.

        Args:
            project_id: str -> GCP Project Id where the data exchange is going to be created
            location: str -> GCP region where the data exchange will be created
            data_exchange_id:str -> ID of the data exchange to create
            display_name:str -> Human-readable display name of the data exchange
            description: str -> Description of the data exchange
            primary_contact: str -> Email or URL of the primary point of contact of the data exchange.
            documentation: str -> Documentation describing the data exchange
            discovery_type: DiscoveryType -> Either DiscoveryType.DISCOVERY_TYPE_PRIVATE or DiscoveryType.DISCOVERY_TYPE_PUBLIC

        Return: DataExchange
        """

        parent = f"projects/{project_id}/locations/{location}"
        logger.info(f"Creating data exchange {data_exchange_id} under {parent}")

        request = bigquery_analyticshub_v1.CreateDataExchangeRequest(
            parent=parent,
            data_exchange_id=data_exchange_id,
            data_exchange=DataExchange(
                display_name=display_name,
                description=description,
                primary_contact=primary_contact,
                documentation=documentation,
                discovery_type=discovery_type,
            ),
        )

        try:
            data_exchange = await self.client.create_data_exchange(request=request)
            logger.info(f"Data exchange {data_exchange.name} created successfully")
            return data_exchange

        except AlreadyExists:
            logger.warning("The data exchange was already created")
            return await self.get_data_exchange(
                project_id=project_id,
                location=location,
                data_exchange_id=data_exchange_id,
            )

        except Exception:
            logger.error(
                f"There was an error creating the data exchange {data_exchange_id} in {project_id =}, in {location =}"
            )
            raise

    async def update_data_exchange(
        self,
        project_id: str,
        location: str,
        data_exchange_id: str,
        display_name: Optional[str] = None,
        description: Optional[str] = None,
        primary_contact: Optional[str] = None,
        documentation: Optional[str] = None,
        discovery_type: Optional[DiscoveryType] = None,
    ) -> DataExchange:
        name = f"projects/{project_id}/locations/{location}/dataExchanges/{data_exchange_id}"
        logger.info(f"Updating data exchange: {name}")

        optional_values = {
            "display_name": display_name,
            "description": description,
            "primary_contact": primary_contact,
            "documentation": documentation,
            "discovery_type": discovery_type,
        }

        values_to_change = {k: v for k, v in optional_values.items() if v is not None}

        if not values_to_change:
            logger.error("There are no values to update")
            raise ValueError(
                f"One of the following values must be specified: {', '.join(optional_values.keys())}"
            )

        logger.debug(f"Values to update: {values_to_change}")
        data_exchange = DataExchange(name=name, **values_to_change)
        update_mask = FieldMask(paths=list(values_to_change.keys()))

        request = bigquery_analyticshub_v1.UpdateDataExchangeRequest(
            data_exchange=data_exchange,
            update_mask=update_mask,
        )

        try:
            new_data_exchange = await self.client.update_data_exchange(request=request)
            logger.info("The data exchange was updated successfully")

            return new_data_exchange

        except NotFound:
            logger.error(f"Data Exchange: {name} was not found.")
            raise ValueError(f"Data Exchange: {name} was not found.")

        except Exception as e:
            logger.error(
                f"There was an error updating the data exchange: {data_exchange.name}. {e}"
            )
            raise

    async def delete_data_exchange(
        self,
        project_id: str,
        location: str,
        data_exchange_id: str,
    ) -> None:
        """
        Delete a data exchange

        Args:
            project_id: The GCP project id that host the data exchange
            location: The GCP Region where the data exchange was created
            data_exchange_id: The ID of the data exchange to be deleted

        Return None
        """
        name = f"projects/{project_id}/locations/{location}/dataExchanges/{data_exchange_id}"

        request = bigquery_analyticshub_v1.DeleteDataExchangeRequest(name=name)

        logger.warning(f"Data exchange: {name} will be deleted.")

        try:
            await self.client.delete_data_exchange(request=request)
            logger.info(f"The data exchange {name} was deleted succesfully")

        except Exception as e:
            logger.error(f"There was en error deleting the data exchange: {name}. {e}")
            raise

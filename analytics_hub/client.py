from google.cloud import bigquery_analyticshub_v1
from google.cloud.bigquery_analyticshub_v1.types import (
    DataExchange,
    DiscoveryType,
    Listing,
    Publisher,
    DataProvider,
    Subscription,
)
from google.api_core.exceptions import AlreadyExists, NotFound
from google.protobuf.field_mask_pb2 import FieldMask
from typing import Optional, Union
from loguru import logger


class AnalyticsHubAsyncClient:
    """
    Code adapted from: https://github.com/googleapis/google-cloud-python/tree/main/packages/google-cloud-bigquery-analyticshub
    and https://docs.cloud.google.com/python/docs/reference/analyticshub/latest/google.cloud.bigquery_analyticshub_v1.services.analytics_hub_service.AnalyticsHubServiceAsyncClient
    """

    _client = None

    @property
    def client(
        self,
    ):
        """Lazily initialize and return the async Analytics Hub client.

        Instantiated on first access so it binds to the active event loop at
        runtime rather than at import time.

        Returns:
            AnalyticsHubServiceAsyncClient instance.
        """
        if not self._client:
            self._client = bigquery_analyticshub_v1.AnalyticsHubServiceAsyncClient()
            logger.debug("Async BigQuery Analytics Hub Client created successfully")

        return self._client

    async def list_data_exchanges(
        self,
        project_id: str,
        location: str,
        page_size: int = 100,
        page_token: Optional[str] = None,
    ) -> dict[str, Union[list[DataExchange], Optional[str]]]:
        """List a page of data exchanges in a GCP project and location.

        Requires the `analyticshub.dataExchanges.list` permission.

        Args:
            project_id: str -> GCP project ID hosting the data exchanges.
            location: str -> GCP region where the data exchanges are hosted.
            page_size: int -> Maximum number of data exchanges to return per page (defaults to 100).
            page_token: Optional[str] -> Page token returned by a previous request.

        Returns:
            Dictionary with keys:
                - `data_exchanges`: list[DataExchange] -> Data exchanges in the current page.
                - `next_page_token`: Optional[str] -> Token for the next page, or None if no more pages.
        """
        logger.info(f"Listing data exchanges from {project_id = } in {location =}")
        parent = f"projects/{project_id}/locations/{location}"

        optional_values = {
            "page_size": page_size,
            "page_token": page_token,
        }
        optional_values = {
            param: val for param, val in optional_values.items() if val is not None
        }

        # Initialize request argument(s)
        request = bigquery_analyticshub_v1.ListDataExchangesRequest(
            parent=parent,
            **optional_values,
        )

        try:
            page_result = await self.client.list_data_exchanges(request=request)

            data_exchanges = list(page_result.data_exchanges)
            next_page_token = page_result.next_page_token or None

            logger.info("Data exchanges retrieved successfully")
            return {
                "data_exchanges": data_exchanges,
                "next_page_token": next_page_token,
            }

        except Exception as e:
            logger.error(
                f"There was an error listing data exchanges from {project_id =} in {location =}. {e}"
            )
            raise

    async def get_data_exchange(
        self, project_id: str, location: str, data_exchange_id: str
    ) -> Optional[DataExchange]:
        """Retrieve a data exchange by ID.

        Public data exchanges can be queried without extra permissions; private
        ones require the `roles/analyticshub.subscriber` role.

        Args:
            project_id: str -> GCP project ID hosting the data exchange.
            location: str -> GCP region where the data exchange is hosted.
            data_exchange_id: str -> ID of the data exchange to retrieve.

        Returns:
            The DataExchange if found, otherwise None.
        """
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
        """Create a data exchange container without creating or linking datasets.

        If the data exchange already exists, returns the existing one instead.

        Args:
            project_id: str -> GCP project ID where the data exchange will be created.
            location: str -> GCP region where the data exchange will be created.
            data_exchange_id: str -> ID of the data exchange to create.
            display_name: str -> Human-readable display name of the data exchange.
            description: Optional[str] -> Short description of the data exchange.
            primary_contact: Optional[str] -> Email or URL of the primary point of contact.
            documentation: Optional[str] -> Documentation describing the data exchange.
            discovery_type: DiscoveryType -> Visibility type (`DISCOVERY_TYPE_PRIVATE` or
                `DISCOVERY_TYPE_PUBLIC`).

        Returns:
            The created or existing DataExchange.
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
        """Update one or more fields of an existing data exchange.

        At least one optional field must be provided.

        Args:
            project_id: str -> GCP project ID hosting the data exchange.
            location: str -> GCP region where the data exchange is hosted.
            data_exchange_id: str -> ID of the data exchange to update.
            display_name: Optional[str] -> New human-readable display name.
            description: Optional[str] -> New description of the data exchange.
            primary_contact: Optional[str] -> New email or URL of the primary point of contact.
            documentation: Optional[str] -> New documentation describing the data exchange.
            discovery_type: Optional[DiscoveryType] -> New visibility type (`DISCOVERY_TYPE_PRIVATE` or
                `DISCOVERY_TYPE_PUBLIC`).

        Returns:
            The updated DataExchange.

        Raises:
            ValueError: If no fields to update are provided or the data exchange
                is not found.
        """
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
        """Delete a data exchange.

        Args:
            project_id: str -> GCP project ID hosting the data exchange.
            location: str -> GCP region where the data exchange was created.
            data_exchange_id: str -> ID of the data exchange to delete.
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

    async def list_listings(
        self,
        project_id: str,
        location: str,
        data_exchange_id: str,
        page_size: int = 100,
        page_token: Optional[str] = None,
    ) -> dict[str, Union[list[Listing], Optional[str]]]:
        """List a page of listings inside a data exchange.

        Requires the Analytics Hub Subscriber role to view and subscribe to
        listings.

        Args:
            project_id: str -> GCP project ID hosting the data exchange.
            location: str -> GCP region where the data exchange was created.
            data_exchange_id: str -> ID of the data exchange whose listings to list.
            page_size: int -> Maximum number of listings to return per page (defaults to 100).
            page_token: Optional[str] -> Page token returned by a previous request.

        Returns:
            Dictionary with keys:
                - `listings`: list[Listing] -> Listings in the current page.
                - `next_page_token`: Optional[str] -> Token for the next page, or None if no more pages.

        Raises:
            ValueError: If the data exchange is not found.
        """
        parent = f"projects/{project_id}/locations/{location}/dataExchanges/{data_exchange_id}"
        logger.info(f"List listings from {parent}")

        optional_values = {
            "page_size": page_size,
            "page_token": page_token,
        }
        optional_values = {
            param: val for param, val in optional_values.items() if val is not None
        }

        request = bigquery_analyticshub_v1.ListListingsRequest(
            parent=parent,
            **optional_values,
        )

        try:
            page_result = await self.client.list_listings(request=request)

            listings = list(page_result.listings)
            next_page_token = page_result.next_page_token or None

            logger.info("Listings retrieved successfully")
            return {
                "listings": listings,
                "next_page_token": next_page_token,
            }

        except NotFound:
            logger.error(f"Data exchange {parent} not found")
            raise ValueError(f"Data exchange {parent} not found")

        except Exception as e:
            logger.error(
                f"There was an error when trying to list the listings from data exchange {parent}. {e}"
            )
            raise

    async def get_listing(
        self,
        project_id: str,
        location: str,
        data_exchange_id: str,
        listing_id: str,
    ) -> Optional[Listing]:
        """Retrieve a listing from a data exchange.

        Args:
            project_id: str -> GCP project ID hosting the data exchange.
            location: str -> GCP region where the data exchange was created.
            data_exchange_id: str -> ID of the parent data exchange.
            listing_id: str -> ID of the listing to retrieve.

        Returns:
            The Listing if found, otherwise None.

        Raises:
            ValueError: If an unexpected error occurs while retrieving the
                listing.
        """
        name = f"projects/{project_id}/locations/{location}/dataExchanges/{data_exchange_id}/listings/{listing_id}"
        logger.info(f"Getting Listing {name}")

        request = bigquery_analyticshub_v1.GetListingRequest(name=name)

        try:
            listing = await self.client.get_listing(request=request)
            logger.info(f"Listing {name} retrieved successfully")

            return listing

        except NotFound:
            logger.warning(f"Listing {name} not found")
            return

        except Exception as e:
            logger.error(f"There was an error getting the Listing {name}. {e}")
            raise

    async def get_subscription(
        self,
        project_id: str,
        location: str,
        subscription_id: str,
    ) -> Optional[Subscription]:
        """Retrieve a subscription by ID.

        Args:
            project_id: str -> Subscriber GCP project ID hosting the subscription.
            location: str -> GCP region where the subscription is hosted.
            subscription_id: str -> ID of the subscription to retrieve.

        Returns:
            The Subscription if found, otherwise None.
        """
        name = f"projects/{project_id}/locations/{location}/subscriptions/{subscription_id}"
        logger.info(f"Getting Subscription {name}")

        request = bigquery_analyticshub_v1.GetSubscriptionRequest(name=name)

        try:
            subscription = await self.client.get_subscription(request=request)
            logger.info(f"Subscription {name} retrieved successfully")

            return subscription

        except NotFound:
            logger.warning(f"Subscription {name} not found")
            return

        except Exception as e:
            logger.error(f"There was an error getting the Subscription {name}. {e}")
            raise

    async def list_subscriber_subscriptions(
        self,
        project_id: str,
        location: str,
        filter: Optional[str] = None,
        page_size: int = 100,
        page_token: Optional[str] = None,
    ) -> dict[str, Union[list[Subscription], Optional[str]]]:
        """List a page of subscriptions owned by a subscriber project and location.

        Args:
            project_id: str -> Subscriber GCP project ID hosting the subscriptions.
            location: str -> GCP region where the subscriptions are hosted.
            filter: Optional[str] -> Filter expression using the full resource name
                of a `listing` or `data_exchange` (or a double-quoted literal matched against both). Examples:
                - 'listing="projects/project_id/locations/location/dataExchanges/data_exchange_id/listings/listing_id"'
                - 'data_exchange="projects/project_id/locations/location/dataExchanges/data_exchange_id"'
                - '"projects/project_id/locations/location/dataExchanges/data_exchange_id/listings/listing_id"'
                - '"projects/project_id/locations/location/dataExchanges/data_exchange_id"'
            page_size: int -> Maximum number of subscriptions to return per page (defaults to 100).
            page_token: Optional[str] -> Page token returned by a previous request.

        Returns:
            Dictionary with keys:
                - `subscriptions`: list[Subscription] -> Subscriptions in the current page.
                - `next_page_token`: Optional[str] -> Token for the next page, or None if no more pages.
        """
        parent = f"projects/{project_id}/locations/{location}"
        logger.info(f"Listing subscriber subscriptions under {parent}")

        optional_values = {
            "filter": filter,
            "page_size": page_size,
            "page_token": page_token,
        }

        optional_values = {
            param: val for param, val in optional_values.items() if val is not None
        }

        request = bigquery_analyticshub_v1.ListSubscriptionsRequest(
            parent=parent, **optional_values
        )

        try:
            page_result = await self.client.list_subscriptions(request=request)

            subscriptions = list(page_result.subscriptions)
            next_page_token = page_result.next_page_token or None

            logger.info("Subscriber subscriptions retrieved successfully")
            return {"subscriptions": subscriptions, "next_page_token": next_page_token}

        except Exception as e:
            logger.error(
                f"There was an error listing subscriber subscriptions under {parent}. {e}"
            )
            raise

    async def list_publisher_subscriptions(
        self,
        project_id: str,
        location: str,
        data_exchange_id: str,
        listing_id: Optional[str] = None,
        include_deleted_subscriptions: bool = False,
        page_size: int = 100,
        page_token: Optional[str] = None,
    ) -> dict[str, Union[list[Subscription], Optional[str]]]:
        """Lists all subscriptions on a given Data Exchange or Listing.

        Args:
            project_id: str -> Publisher GCP project ID hosting the data exchange.
            location: str -> GCP region where the data exchange is hosted.
            data_exchange_id: str -> ID of the data exchange.
            listing_id: Optional[str] -> ID of the listing. If omitted, lists
                subscriptions on the data exchange itself.
            include_deleted_subscriptions: bool -> If True, includes deleted
                subscriptions from the last 63 days (defaults to False).
            page_size: int -> Maximum number of subscriptions to return per page (defaults to 100).
            page_token: Optional[str] -> Page token returned by a previous request.

        Returns:
            Dictionary with keys:
                - `subscriptions`: list[Subscription] -> Subscriptions in the current page.
                - `next_page_token`: Optional[str] -> Token for the next page, or None if no more pages.

        Raises:
            ValueError: If the data exchange or listing is not found.
        """
        resource = f"projects/{project_id}/locations/{location}/dataExchanges/{data_exchange_id}"
        if listing_id:
            resource = f"{resource}/listings/{listing_id}"

        logger.info(f"Listing publisher subscriptions for {resource}")

        optional_values = {
            "include_deleted_subscriptions": include_deleted_subscriptions,
            "page_size": page_size,
            "page_token": page_token,
        }
        optional_values = {
            param: val for param, val in optional_values.items() if val is not None
        }

        request = bigquery_analyticshub_v1.ListSharedResourceSubscriptionsRequest(
            resource=resource, **optional_values
        )

        try:
            page_result = await self.client.list_shared_resource_subscriptions(
                request=request
            )

            subscriptions = list(page_result.shared_resource_subscriptions)
            next_page_token = page_result.next_page_token or None

            logger.info("Publisher subscriptions retrieved successfully")
            return {"subscriptions": subscriptions, "next_page_token": next_page_token}

        except NotFound:
            logger.error(f"Resource {resource} not found")
            raise ValueError(f"Resource {resource} not found")

        except Exception as e:
            logger.error(
                f"There was an error listing publisher subscriptions for {resource}. {e}"
            )
            raise

    async def delete_subscription(
        self,
        project_id: str,
        location: str,
        subscription_id: str,
    ) -> None:
        """Delete a subscription (subscriber-side) and its linked dataset.

        Waits for the long-running deletion operation to complete.

        Args:
            project_id: str -> Subscriber GCP project ID hosting the subscription.
            location: str -> GCP region where the subscription is hosted.
            subscription_id: str -> ID of the subscription to delete.

        Raises:
            NotFound: If the subscription does not exist.
        """
        name = f"projects/{project_id}/locations/{location}/subscriptions/{subscription_id}"
        logger.warning(f"Subscription: {name} will be deleted.")

        request = bigquery_analyticshub_v1.DeleteSubscriptionRequest(name=name)

        try:
            operation = await self.client.delete_subscription(request=request)
            await operation.result()
            logger.info(f"Subscription {name} deleted successfully")

        except NotFound:
            logger.error(f"Subscription {name} not found")
            raise

        except Exception as e:
            logger.error(f"There was an error deleting the subscription {name}. {e}")
            raise

    async def revoke_subscription(
        self,
        project_id: str,
        location: str,
        subscription_id: str,
        revoke_commercial: bool = False,
    ) -> None:
        """Revoke an active subscription (publisher-side access removal).

        Cuts off subscriber query access immediately; the linked dataset remains
        in the subscriber project until the subscriber deletes it.

        Args:
            project_id: str -> Subscriber GCP project ID hosting the subscription.
            location: str -> GCP region where the subscription is hosted.
            subscription_id: str -> ID of the subscription to revoke.
            revoke_commercial: bool -> Must be True to revoke a commercial
                subscription (defaults to False).

        Raises:
            NotFound: If the subscription does not exist.
        """
        name = f"projects/{project_id}/locations/{location}/subscriptions/{subscription_id}"
        logger.warning(f"Subscription: {name} will be revoked.")

        request = bigquery_analyticshub_v1.RevokeSubscriptionRequest(
            name=name,
            revoke_commercial=revoke_commercial,
        )

        try:
            await self.client.revoke_subscription(request=request)
            logger.info(f"Subscription {name} revoked successfully")

        except NotFound:
            logger.error(f"Subscription {name} not found")
            raise

        except Exception as e:
            logger.error(f"There was an error revoking the subscription {name}. {e}")
            raise

    async def subscribe_listing(
        self,
        destination_project_id: str,
        destination_dataset_id: str,
        destination_location: str,
        host_project_id: str,
        host_location: str,
        data_exchange_id: str,
        listing_id: str,
    ) -> Subscription:
        """Subscribe to a listing by creating a linked dataset in the destination project.

        The listing and destination dataset must be in the same location.
        `destination_dataset_id` must not be previously created, even if empty,
        otherwise GCP raises `AlreadyExists`. If a subscription for the same
        listing and `destination_dataset_id` already exists, returns that
        existing `Subscription`.

        Required roles:
            - Destination project: BigQuery Data Editor, Analytics Hub
              Subscription Owner, BigQuery Job User.
            - Host project: Analytics Hub Subscriber (on the listing, data
              exchange, or project).

        Args:
            destination_project_id: str -> GCP project ID where the linked dataset will
                be created.
            destination_dataset_id: str -> ID for the linked BigQuery dataset.
            destination_location: str -> GCP region for the linked dataset.
            host_project_id: str -> GCP project ID hosting the listing.
            host_location: str -> GCP region where the listing is hosted.
            data_exchange_id: str -> ID of the data exchange containing the listing.
            listing_id: str -> ID of the listing to subscribe to.

        Returns:
            The created or existing Subscription.

        Raises:
            ValueError: If the listing is not found.
            AlreadyExists: If `destination_dataset_id` already exists as a
                regular dataset or is linked to a different listing.
        """

        # Initialize request argument(s)
        destination_dataset = bigquery_analyticshub_v1.DestinationDataset()
        destination_dataset.dataset_reference.dataset_id = destination_dataset_id
        destination_dataset.dataset_reference.project_id = destination_project_id
        destination_dataset.location = destination_location

        name = f"projects/{host_project_id}/locations/{host_location}/dataExchanges/{data_exchange_id}/listings/{listing_id}"
        logger.info(f"Subscribing to the listing {name}")

        request = bigquery_analyticshub_v1.SubscribeListingRequest(
            destination_dataset=destination_dataset,
            name=name,
        )

        try:
            response = await self.client.subscribe_listing(request=request)
            logger.info(f"Subscription to listing {name} was created successfully")
            return response.subscription

        except AlreadyExists:
            logger.debug(
                f"Checking if a subscription to the listing {name} already exists "
                f"for dataset '{destination_project_id}.{destination_dataset_id}'."
            )

            dataset_suffix = f"/datasets/{destination_dataset_id}"
            next_page_token = None

            while True:
                result = await self.list_subscriber_subscriptions(
                    project_id=destination_project_id,
                    location=destination_location,
                    filter=f'listing="{name}"',
                    page_token=next_page_token,
                )

                for subscription in result["subscriptions"]:
                    linked_resources = []
                    linked_resources.extend(subscription.linked_dataset_map.values())
                    linked_resources.extend(subscription.linked_resources)

                    for resource in linked_resources:
                        if resource.linked_dataset.endswith(dataset_suffix):
                            logger.warning(
                                f"The subscription to the listing {name} already exists. "
                                f"Linked dataset: 'projects/{destination_project_id}/datasets/{destination_dataset_id}'"
                            )
                            return subscription

                next_page_token = result["next_page_token"]
                if not next_page_token:
                    break

            logger.error(
                f"Dataset '{destination_project_id}.{destination_dataset_id}' already exists "
                f"and is not linked to listing {name}."
            )
            raise

        except NotFound:
            logger.error(f"Listing {name} not found")
            raise ValueError(f"Listing {name} not found")

        except Exception as e:
            logger.error(f"There was an error subscribing to listing {name}. {e}")
            raise

    async def create_listing(
        self,
        project_id: str,
        location: str,
        data_exchange_id: str,
        dataset_id: str,
        listing_id: str,
        display_name: str,
        description: Optional[str] = None,
        primary_contact: Optional[str] = None,
        documentation: Optional[str] = None,
        data_provider: Optional[DataProvider] = None,
        categories: Optional[
            list[Listing.Category]
        ] = None,  # up to five categories, see https://docs.cloud.google.com/python/docs/reference/analyticshub/latest/google.cloud.bigquery_analyticshub_v1.types.Listing.Category
        publisher: Optional[
            Publisher
        ] = None,  # see https://docs.cloud.google.com/python/docs/reference/analyticshub/latest/google.cloud.bigquery_analyticshub_v1.types.Publisher
        request_access: Optional[str] = None,
    ) -> Listing:
        """Create a listing in a data exchange backed by a BigQuery dataset.

        Args:
            project_id: str -> GCP project ID hosting both the dataset and data exchange.
            location: str -> GCP region of the data exchange.
            data_exchange_id: str -> ID of the data exchange where the listing is created.
            dataset_id: str -> BigQuery dataset ID to publish as a listing.
            listing_id: str -> ID of the listing to create.
            display_name: str -> Human-readable display name of the listing.
            description: Optional[str] -> Short description of the listing.
            primary_contact: Optional[str] -> Email or URL of the primary point of contact.
            documentation: Optional[str] -> Documentation describing the listing.
            data_provider: Optional[DataProvider] -> Details of the data provider owning the source data.
            categories: Optional[list[Listing.Category]] -> Categories classifying the listing (up to five).
            publisher: Optional[Publisher] -> Publisher details for the listing.
            request_access: Optional[str] -> Email or URL subscribers can use to request access
                (max 1000 bytes).

        Returns:
            The created Listing.
        """

        dataset_path = f"projects/{project_id}/datasets/{dataset_id}"
        data_exchange = f"projects/{project_id}/locations/{location}/dataExchanges/{data_exchange_id}"

        logger.info(f"Creating listing from dataset: {dataset_path}")
        logger.info(f"Data exchange to be used to create the listing: {data_exchange}")

        listing = bigquery_analyticshub_v1.Listing(
            bigquery_dataset=Listing.BigQueryDatasetSource(dataset=dataset_path),
            display_name=display_name,
            description=description,
            primary_contact=primary_contact,
            documentation=documentation,
            data_provider=data_provider,
            categories=categories,
            publisher=publisher,
            request_access=request_access,
        )

        request = bigquery_analyticshub_v1.CreateListingRequest(
            parent=data_exchange, listing_id=listing_id, listing=listing
        )

        try:
            listing = await self.client.create_listing(request=request)
            logger.info(
                f"Listing {data_exchange}/listings/{listing_id} created successfully"
            )
            return listing

        # Here it is not useful to return the listing id after an AlreadyExists exception because it is possible that they want to create
        # the same listing but with another dataset_id, in which case should raise an error.
        except Exception as e:
            logger.error(
                f"There was an error creating the listing: {listing_id} under the data_exchange: {data_exchange}. {e}"
            )
            raise

    async def update_listing(
        self,
        project_id: str,
        location: str,
        data_exchange_id: str,
        listing_id: str,
        display_name: Optional[str] = None,
        description: Optional[str] = None,
        primary_contact: Optional[str] = None,
        documentation: Optional[str] = None,
        data_provider: Optional[DataProvider] = None,
        categories: Optional[list[Listing.Category]] = None,
        publisher: Optional[Publisher] = None,
        request_access: Optional[str] = None,
        discovery_type: Optional[DiscoveryType] = None,
    ) -> Listing:
        """Update one or more fields of an existing listing.

        At least one optional field must be provided.

        Args:
            project_id: str -> GCP project ID hosting the data exchange.
            location: str -> GCP region where the data exchange is hosted.
            data_exchange_id: str -> ID of the parent data exchange.
            listing_id: str -> ID of the listing to update.
            display_name: Optional[str] -> New human-readable display name.
            description: Optional[str] -> New description of the listing.
            primary_contact: Optional[str] -> New email or URL of the primary point of contact.
            documentation: Optional[str] -> New documentation describing the listing.
            data_provider: Optional[DataProvider] -> New data provider details.
            categories: Optional[list[Listing.Category]] -> New categories classifying the listing (up to five).
            publisher: Optional[Publisher] -> New publisher details for the listing.
            request_access: Optional[str] -> New email or URL to request access (max 1000 bytes).
            discovery_type: Optional[DiscoveryType] -> New visibility type (`DISCOVERY_TYPE_PRIVATE` or
                `DISCOVERY_TYPE_PUBLIC`).

        Returns:
            The updated Listing.

        Raises:
            ValueError: If no fields to update are provided or the listing
                is not found.
        """
        name = f"projects/{project_id}/locations/{location}/dataExchanges/{data_exchange_id}/listings/{listing_id}"
        logger.info(f"Updating listing: {name}")

        optional_values = {
            "display_name": display_name,
            "description": description,
            "primary_contact": primary_contact,
            "documentation": documentation,
            "data_provider": data_provider,
            "categories": categories,
            "publisher": publisher,
            "request_access": request_access,
            "discovery_type": discovery_type,
        }

        values_to_change = {k: v for k, v in optional_values.items() if v is not None}

        if not values_to_change:
            logger.error("There are no values to update")
            raise ValueError(
                f"One of the following values must be specified: {', '.join(optional_values.keys())}"
            )

        logger.debug(f"Values to update: {values_to_change}")
        listing = Listing(name=name, **values_to_change)
        update_mask = FieldMask(paths=list(values_to_change.keys()))

        request = bigquery_analyticshub_v1.UpdateListingRequest(
            listing=listing,
            update_mask=update_mask,
        )

        try:
            new_listing = await self.client.update_listing(request=request)
            logger.info("The listing was updated successfully")

            return new_listing

        except NotFound:
            logger.error(f"Listing: {name} was not found.")
            raise ValueError(f"Listing: {name} was not found.")

        except Exception as e:
            logger.error(
                f"There was an error updating the listing: {listing.name}. {e}"
            )
            raise

    async def delete_listing(
        self,
        project_id: str,
        location: str,
        data_exchange_id: str,
        listing_id: str,
    ) -> None:
        """Delete a listing from a data exchange.

        Args:
            project_id: str -> GCP project ID hosting the data exchange.
            location: str -> GCP region where the data exchange is hosted.
            data_exchange_id: str -> ID of the parent data exchange.
            listing_id: str -> ID of the listing to delete.

        Raises:
            NotFound: If the listing does not exist.
        """
        name = f"projects/{project_id}/locations/{location}/dataExchanges/{data_exchange_id}/listings/{listing_id}"
        logger.warning(f"Listing Id to be deleted: {listing_id}")
        request = bigquery_analyticshub_v1.DeleteListingRequest(name=name)

        try:
            await self.client.delete_listing(request=request)
            logger.info(f"Listing Id: {name} successfully deleted")

        except NotFound:
            logger.error(f"Listing id {name} not found")
            raise

        except Exception as e:
            logger.error(f"Error during the deletion of listing id: {name}. {e}")
            raise
